# 把 Qwen3.5-4B（多模态 ConditionalGeneration）checkpoint 转成纯文本 Qwen3_5ForCausalLM checkpoint。
# 只保留 model.language_model.* -> model.*；丢弃视觉塔 model.visual.* 与 mtp.*。
import json, os, shutil, sys, time
from pathlib import Path
from safetensors import safe_open
from safetensors.torch import save_file

SRC = Path(r'G:\守夜大模型\训练\Qwen3.5-4B')
DST = Path(r'G:\守夜大模型\训练\Qwen3.5-4B-text')

def main():
    DST.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((SRC / 'config.json').read_text(encoding='utf-8'))
    tc = dict(cfg['text_config'])
    tc['architectures'] = ['Qwen3_5ForCausalLM']
    tc['model_type'] = tc.get('model_type', 'qwen3_5_text')
    (DST / 'config.json').write_text(json.dumps(tc, ensure_ascii=False, indent=2), encoding='utf-8')
    for name in ('tokenizer.json', 'tokenizer_config.json', 'vocab.json', 'merges.txt',
                 'chat_template.jinja', 'generation_config.json'):
        s = SRC / name
        if s.exists():
            shutil.copy2(s, DST / name)

    idx = json.loads((SRC / 'model.safetensors.index.json').read_text(encoding='utf-8'))
    wm = idx['weight_map']
    files = {}
    for k, f in wm.items():
        if k.startswith('model.language_model.'):
            files.setdefault(f, []).append(k)
    print('text shards:', {f: len(v) for f, v in files.items()})

    MAX = 1_500_000_000
    part = 0
    weight_map = {}
    cur = {}
    cur_size = 0
    def flush():
        nonlocal part, cur, cur_size
        if not cur:
            return
        part += 1
        name = f'model-{part:05d}.safetensors'
        save_file(cur, str(DST / name))
        for k in cur:
            weight_map[k] = name
        print(f'  wrote {name}: {len(cur)} tensors, {cur_size/1e6:.0f} MB', flush=True)
        cur = {}
        cur_size = 0

    t0 = time.time()
    for f in sorted(files):
        print('reading', f, flush=True)
        with safe_open(str(SRC / f), framework='pt', device='cpu') as h:
            for k in files[f]:
                t = h.get_tensor(k)
                nk = 'model.' + k[len('model.language_model.'):]
                sz = t.numel() * t.element_size()
                if cur and cur_size + sz > MAX:
                    flush()
                cur[nk] = t.contiguous()
                cur_size += sz
                print(f'   {nk} {tuple(t.shape)} {t.dtype}', flush=True) if nk.endswith('embed_tokens.weight') else None
        flush()
    flush()

    (DST / 'model.safetensors.index.json').write_text(json.dumps(
        {'metadata': {'total_size': sum(v['data_offsets'][1] for k, v in []) if False else 0},
         'weight_map': weight_map}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'done {part} shards, {len(weight_map)} tensors, {time.time()-t0:.0f}s')

if __name__ == '__main__':
    main()
