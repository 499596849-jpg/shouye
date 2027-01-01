# 守夜 QLoRA 微调：Qwen3.5-4B (text) 4-bit nf4 + LoRA，8GB 显存。
# 用法: python train_qlora.py --model Qwen3.5-4B-text --data ..\训练数据\train.jsonl --out lora-out
import argparse, json, math, os, random, sys, time
os.environ.setdefault('PYTORCH_CUDA_ALLOC_CONF', 'max_split_size_mb:128')
from pathlib import Path
import torch
from torch.utils.data import Dataset, DataLoader
from transformers import AutoTokenizer, Qwen3_5ForCausalLM, BitsAndBytesConfig
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training

def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)

class ChatDS(Dataset):
    def __init__(self, path, tok, max_len, limit=0):
        self.items = []
        lines = open(path, encoding='utf-8').read().splitlines()
        if limit:
            lines = lines[:limit]
        for l in lines:
            m = json.loads(l)['messages']
            full = tok.apply_chat_template(m, tokenize=False, add_generation_prompt=False, enable_thinking=False)
            prompt = tok.apply_chat_template(m[:-1], tokenize=False, add_generation_prompt=True, enable_thinking=False)
            ids = tok(full, add_special_tokens=False).input_ids
            pids = tok(prompt, add_special_tokens=False).input_ids
            if ids[:len(pids)] != pids:
                log('WARN prefix mismatch, skip'); continue
            if len(pids) >= max_len:
                log('WARN prompt too long, skip'); continue
            ids = ids[:max_len]
            labels = [-100] * len(pids) + ids[len(pids):]
            if sum(1 for x in labels if x != -100) < 2:
                continue
            self.items.append((ids, labels))
    def __len__(self):
        return len(self.items)
    def __getitem__(self, i):
        return self.items[i]

def collate(batch, pad_id):
    mx = max(len(x[0]) for x in batch)
    input_ids, labels, mask = [], [], []
    for ids, lab in batch:
        n = mx - len(ids)
        input_ids.append(ids + [pad_id] * n)
        labels.append(lab + [-100] * n)
        mask.append([1] * len(ids) + [0] * n)
    return {'input_ids': torch.tensor(input_ids), 'labels': torch.tensor(labels),
            'attention_mask': torch.tensor(mask)}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', default=r'G:\守夜大模型\训练\Qwen3.5-4B-text')
    ap.add_argument('--data', default=r'G:\守夜大模型\训练数据\train.jsonl')
    ap.add_argument('--val', default=r'G:\守夜大模型\训练数据\val.jsonl')
    ap.add_argument('--out', default=r'G:\守夜大模型\训练\lora-out')
    ap.add_argument('--epochs', type=int, default=1)
    ap.add_argument('--max-len', type=int, default=384)
    ap.add_argument('--batch', type=int, default=2)
    ap.add_argument('--accum', type=int, default=8)
    ap.add_argument('--lr', type=float, default=1e-4)
    ap.add_argument('--r', type=int, default=16)
    ap.add_argument('--alpha', type=int, default=32)
    ap.add_argument('--dropout', type=float, default=0.05)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--val-limit', type=int, default=64)
    ap.add_argument('--max-steps', type=int, default=0)
    ap.add_argument('--log-every', type=int, default=5)
    ap.add_argument('--smoke', action='store_true')
    a = ap.parse_args()

    random.seed(20270101); torch.manual_seed(20270101)
    assert torch.cuda.is_available(), 'CUDA 不可用'
    log('torch', torch.__version__, 'cuda', torch.version.cuda, torch.cuda.get_device_name(0),
        'free GB', round(torch.cuda.mem_get_info()[0] / 1e9, 2))

    tok = AutoTokenizer.from_pretrained(a.model, trust_remote_code=True, local_files_only=True)
    train = ChatDS(a.data, tok, a.max_len, a.limit)
    val = ChatDS(a.val, tok, a.max_len, a.val_limit)
    log('train', len(train), 'val', len(val), 'max_len', a.max_len)
    if len(train) == 0:
        raise SystemExit('no training data')

    bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4',
                             bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.float16)
    t0 = time.time()
    model = Qwen3_5ForCausalLM.from_pretrained(
        a.model, quantization_config=bnb, dtype=torch.float16,
        device_map={'': 0}, low_cpu_mem_usage=True, local_files_only=True,
        attn_implementation='sdpa', use_kernels=False)
    log('model loaded in %.0fs, mem GB' % (time.time() - t0), round(torch.cuda.memory_allocated() / 1e9, 2))
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True,
                                            gradient_checkpointing_kwargs={'use_reentrant': False})
    # prepare_model_for_kbit_training 会把冻结的 fp16 参数全升成 fp32；embedding 有 6.35 亿参数，
    # 升 fp32 会多占 1.27GB 显存（8GB 卡扛不住）。embedding 不参与训练，降回 fp16。
    try:
        E = model.get_input_embeddings()
        E.weight.data = E.weight.data.to(torch.float16)
        O = model.get_output_embeddings()
        if O is not None and O.weight.data_ptr() != E.weight.data_ptr():
            O.weight.data = O.weight.data.to(torch.float16)
        torch.cuda.empty_cache()
        log('embedding cast back to fp16, mem GB', round(torch.cuda.memory_allocated() / 1e9, 2))
    except Exception as e:  # noqa
        log('WARN embedding cast skipped:', e)
    targets = r'(?:.*\.)?(q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj|in_proj_qkv|in_proj_z|out_proj)$'
    lcfg = LoraConfig(r=a.r, lora_alpha=a.alpha, lora_dropout=a.dropout, bias='none',
                      task_type='CAUSAL_LM', target_modules=targets)
    model = get_peft_model(model, lcfg)
    model.config.use_cache = False
    ntr = sum(p.numel() for p in model.parameters() if p.requires_grad)
    nall = sum(p.numel() for p in model.parameters())
    log('lora params', ntr, 'all', nall, '%.2f%%' % (100 * ntr / nall),
        'alloc GB', round(torch.cuda.memory_allocated() / 1e9, 2),
        'reserved GB', round(torch.cuda.memory_reserved() / 1e9, 2))
    model.print_trainable_parameters()

    pad_id = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    dl = DataLoader(train, batch_size=a.batch, shuffle=True, collate_fn=lambda b: collate(b, pad_id))
    steps_per_epoch = math.ceil(len(dl) / a.accum)
    total = steps_per_epoch * a.epochs
    if a.max_steps:
        total = min(total, a.max_steps)
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=a.lr, weight_decay=0.0)
    warm = min(20, max(1, total // 20))
    def lr_at(s):
        if s < warm:
            return a.lr * (s + 1) / warm
        p = (s - warm) / max(1, total - warm)
        return a.lr * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * min(1.0, p))))
    log('steps/epoch', steps_per_epoch, 'total', total, 'effective batch', a.batch * a.accum)

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    logf = open(out / 'train.log', 'a', encoding='utf-8')
    def logboth(*x):
        s = ' '.join(str(i) for i in x)
        log(s); logf.write(time.strftime('%H:%M:%S ') + s + '\n'); logf.flush()

    if a.batch != 1:
        raise SystemExit('当前只支持 batch=1（样本按右填充，答案在末尾）')
    def calc_loss(b):
        # 只对答案末尾 A 个 token 计算 lm_head：取最后 A+1 个位置的 hidden，丢最后一个位置，
        # 得到预测答案的 A 个位置，避免整条 384 token × 248320 词表的 logits（省约 1.3GB）。
        lab = b['labels']; mask = lab != -100
        A = int(mask.sum())
        o = model(input_ids=b['input_ids'], attention_mask=b['attention_mask'], logits_to_keep=A + 1)
        logits = o.logits[0, :A]
        return torch.nn.functional.cross_entropy(logits.float(), lab[mask])

    model.train()
    gstep = 0; micro = 0; t1 = time.time(); run = 0.0; nrun = 0
    for epoch in range(a.epochs):
        for batch in dl:
            b = {k: v.to('cuda') for k, v in batch.items()}
            loss = calc_loss(b)
            (loss / a.accum).backward()
            run += float(loss.detach()); nrun += 1; micro += 1
            if micro % a.accum == 0:
                for group in opt.param_groups:
                    group['lr'] = lr_at(gstep)
                torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad], 1.0)
                opt.step(); opt.zero_grad(set_to_none=True)
                gstep += 1
                if gstep % a.log_every == 0 or gstep == 1:
                    logboth(f'epoch {epoch+1} step {gstep}/{total} loss {run/max(1,nrun):.4f} '
                            f'lr {opt.param_groups[0]["lr"]:.2e} '
                            f'{(time.time()-t1)/max(1,micro/a.accum):.1f}s/step mem {torch.cuda.memory_allocated()/1e9:.2f}G '
                            f'rsv {torch.cuda.memory_reserved()/1e9:.2f}G')
                    t1 = time.time(); micro = 0; run = 0.0; nrun = 0
                if gstep % 50 == 0:
                    model.save_pretrained(out / 'checkpoint'); logboth('checkpoint saved', gstep)
                if a.max_steps and gstep >= a.max_steps:
                    break
                if a.smoke and gstep >= 2:
                    break
            del b, loss
        if a.smoke and gstep >= 2:
            break
        # 验证
        if len(val):
            model.eval(); vl = 0.0; vn = 0
            with torch.no_grad():
                for batch in DataLoader(val, batch_size=1, collate_fn=lambda b: collate(b, pad_id)):
                    b = {k: v.to('cuda') for k, v in batch.items()}
                    vl += float(calc_loss(b)); vn += 1
            model.train()
            logboth(f'VAL epoch {epoch+1} loss {vl/max(1,vn):.4f} ({vn})')
        if a.smoke:
            break
        model.save_pretrained(out / f'epoch{epoch+1}'); logboth('saved epoch', epoch + 1)
        torch.cuda.empty_cache()

    model.save_pretrained(out / 'final')
    tok.save_pretrained(out / 'final')
    logboth('DONE', 'steps', gstep)
    logf.close()

if __name__ == '__main__':
    main()
