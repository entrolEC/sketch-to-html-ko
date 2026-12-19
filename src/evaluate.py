"""생성 결과를 채점한다.  예) python src/evaluate.py results/base.jsonl results/lora.jsonl"""
import json
import sys

import numpy as np

from metrics import Scorer
from sketch import ROOT

sc = Scorer(open(f'{ROOT}/src/kit.css', encoding='utf-8').read())
for path in sys.argv[1:]:
    rows = [json.loads(l) for l in open(path, encoding='utf-8')]
    for r in rows:
        r['score'] = sc(r['ref'], r['pred'])
    with open(path, 'w', encoding='utf-8') as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in rows)
    print(path, len(rows), {k: round(float(np.mean([r['score'][k] for r in rows])), 3) for k in rows[0]['score']}, '장당', round(float(np.mean([r['sec'] for r in rows])), 1), '초')
sc.close()
