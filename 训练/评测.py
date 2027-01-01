# 验证集 loss 评测：基础模型 vs 微调模型（4bit，只算助手回复 token）。
# 用法: python 评测.py --adapter "" --out eval-base.json
#       python 评测.py --adapter lora-out/final --out eval-tuned.json
import argparse, json, sys, time, os
from pathlib import Path
os.environ.setdefault('PYTORCH_CUDA_ALLOC_CONF', 'max_split_size_mb:128')
import torch
from transformers import AutoTokenizer, Qwen3_5ForCausalLM, BitsAndBytesConfig
sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_qlora import ChatDS, collate

def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', default=r'G:\守夜大模型\训练\Qwen3.5-4B-text')
    ap.add_argument('--adapter', default='')
    ap.add_argument('--val', default=r'G:\守夜大模型\训练数据\val.jsonl')
    ap.add_argument('--limit', type=int, default=365)
    ap.add_argument('--max-len', type=int, default=384)
    ap.add_argument('--out', default='')
    a = ap.parse_args()

    tok = AutoTokenizer.from_pretrained(a.model, local_files_only=True)
    ds = ChatDS(a.val, tok, a.max_len, a.limit)
    log('val samples', len(ds))
    bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4',
                             bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.float16)
    model = Qwen3_5ForCausalLM.from_pretrained(
        a.model, quantization_config=bnb, dtype=torch.float16, device_map={'': 0},
        low_cpu_mem_usage=True, local_files_only=True, attn_implementation='sdpa', use_kernels=False)
    model.config.use_cache = False
    if a.adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, a.adapter, is_trainable=False)
        log('adapter loaded', a.adapter)
    model.eval()
    pad_id = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    losses = []
    t0 = time.time()
    with torch.no_grad():
        for i in range(len(ds)):
            b = {k: v.to('cuda') for k, v in collate([ds[i]], pad_id).items()}
            lab = b['labels']; mask = lab != -100
            A = int(mask.sum())
            o = model(input_ids=b['input_ids'], attention_mask=b['attention_mask'], logits_to_keep=A + 1)
            loss = torch.nn.functional.cross_entropy(o.logits[0, :A].float(), lab[mask])
            losses.append(float(loss))
            if (i + 1) % 50 == 0:
                log('done', i + 1, 'mean', round(sum(losses) / len(losses), 4), 'eta s', round((time.time() - t0) / (i + 1) * (len(ds) - i - 1)))
    mean = sum(losses) / len(losses)
    res = {'adapter': a.adapter or 'base', 'n': len(losses), 'mean_loss': mean, 'losses': losses}
    log('RESULT', json.dumps({'adapter': res['adapter'], 'n': res['n'], 'mean_loss': round(mean, 4)}))
    if a.out:
        Path(a.out).write_text(json.dumps(res, ensure_ascii=False), encoding='utf-8')

if __name__ == '__main__':
    main()
