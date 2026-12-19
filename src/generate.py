"""손그림을 넣어 HTML을 생성한다.
예) python src/generate.py --data data/test_unseen --n 100 --out results/base.jsonl --detail
    python src/generate.py --data data/test_unseen --n 100 --out results/lora.jsonl --adapter adapters/main"""
import argparse
import json
import re
import time

import mlx.core as mx
from mlx_vlm import generate, load
from mlx_vlm.prompt_utils import apply_chat_template
from mlx_vlm.utils import load_config

from photo import load_photo
from prompts import DETAIL, SHORT

a = argparse.ArgumentParser()
a.add_argument('--model', default='models/qwen3-vl-2b-4bit')
a.add_argument('--adapter')
a.add_argument('--data', required=True)
a.add_argument('--n', type=int, default=100)
a.add_argument('--out', required=True)
a.add_argument('--detail', action='store_true', help='규칙을 설명한 긴 지시문 사용 (학습하지 않은 모델용)')
a.add_argument('--max-tokens', type=int, default=1200)
a = a.parse_args()

model, processor = load(a.model, adapter_path=a.adapter)
prompt = apply_chat_template(processor, load_config(a.model), DETAIL if a.detail else SHORT, num_images=1)
rows = [json.loads(l) for l in open(f'{a.data}/metadata.jsonl', encoding='utf-8')][:a.n]
with open(a.out, 'w', encoding='utf-8') as f:
    for i, r in enumerate(rows, 1):
        t = time.time()
        g = generate(model, processor, prompt, image=[load_photo(f'{a.data}/{r["image"]}')], max_tokens=a.max_tokens, temperature=0.0, verbose=False)
        text = re.sub(r'^```(?:html)?\s*|\s*```\s*$', '', g.text.strip())
        f.write(json.dumps({'image': r['image'], 'domain': r['domain'], 'layout': r['layout'], 'font': r['font'], 'ref': r['html'], 'pred': text,
                            'sec': round(time.time() - t, 2), 'prompt_tokens': g.prompt_tokens, 'new_tokens': g.generation_tokens}, ensure_ascii=False) + '\n')
        f.flush()
        print(f'{i}/{len(rows)} {time.time() - t:.1f}초 입력 {g.prompt_tokens} 출력 {g.generation_tokens}', flush=True)
print(f'최대 메모리 {mx.get_peak_memory() / 1e9:.1f}GB')
