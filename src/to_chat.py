"""metadata.jsonl을 mlx-vlm 학습 형식으로 바꾼다.  예) python src/to_chat.py data"""
import json
import os
import sys

from prompts import SHORT

root = os.path.abspath(sys.argv[1])
os.makedirs(f'{root}/chat', exist_ok=True)
for split, out in (('train', 'train'), ('val', 'validation')):
    if not os.path.exists(f'{root}/{split}/metadata.jsonl'):
        continue
    with open(f'{root}/chat/{out}.jsonl', 'w', encoding='utf-8') as f:
        for n, line in enumerate(open(f'{root}/{split}/metadata.jsonl', encoding='utf-8'), 1):
            r = json.loads(line)
            f.write(json.dumps({'images': [f'{root}/{split}/{r["image"]}'],
                                'messages': [{'role': 'user', 'content': SHORT}, {'role': 'assistant', 'content': r['html']}]}, ensure_ascii=False) + '\n')
    print(out, n)
