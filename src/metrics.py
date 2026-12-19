"""정답 HTML과 생성한 HTML을 비교한다.
- layout : 요소 종류별로 화면에서 겹치는 면적(IoU)을 구해 면적으로 가중 평균 (Sketch2Code의 방식)
- text   : 글자 조각끼리 가장 비슷한 짝을 찾아 평균 (Design2Code의 방식)
- tree   : 정답의 '부모-자식 태그' 조각 중 생성 결과에도 있는 비율 (WebCode2M의 TreeBLEU)
"""
from collections import Counter

import numpy as np
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from scipy.optimize import linear_sum_assignment

from sketch import EXTRACT

KINDS = ['text', 'img', 'button', 'sub', 'input', 'select', 'textarea', 'check', 'card', 'th', 'td']


class Scorer:
    def __init__(self, css):
        self.pw = sync_playwright().start()
        self.page = self.pw.chromium.launch(channel='chrome', headless=True).new_page()
        self.css = css

    def close(self):
        self.pw.stop()

    def render(self, html, png=None):
        self.page.set_viewport_size({'width': 390 if 'class="mobile"' in html[:60] else 800, 'height': 600})
        self.page.set_content(f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{self.css}</style></head>{html}</html>')
        if png:
            self.page.locator('body').screenshot(path=png)
        return self.page.evaluate(EXTRACT)

    def layout(self, a, b, step=4):
        shape = (int(max(a['h'], b['h']) / step) + 2, int(max(a['w'], b['w']) / step) + 2)
        num = den = 0
        for k in KINDS:
            m = []
            for p in (a, b):
                z = np.zeros(shape, bool)
                for it in p['items']:
                    if it['k'] == k:
                        x, y, w, h = [v / step for v in it['b']]
                        z[max(0, int(y)):int(np.ceil(y + h)), max(0, int(x)):int(np.ceil(x + w))] = True
                m.append(z)
            union = (m[0] | m[1]).sum()
            num += (m[0] & m[1]).sum()
            den += union
        return num / den if den else 0.0

    @staticmethod
    def dice(a, b):
        a, b = Counter(a), Counter(b)
        return 2 * sum((a & b).values()) / max(1, sum(a.values()) + sum(b.values()))

    def text(self, a, b):
        s, t = ([i['s'] for i in p['items'] if i['k'] == 'text'] for p in (a, b))
        if not s or not t:
            return float(not s and not t)
        m = np.array([[self.dice(x, y) for y in t] for x in s])
        return m[linear_sum_assignment(-m)].sum() / max(len(s), len(t))   # 빠지거나 더 만든 글자는 0점

    @staticmethod
    def tree(a, b):
        def parts(html):
            name = lambda e: '.'.join([e.name] + e.get('class', []))
            return Counter((name(e), *[name(c) for c in e.find_all(recursive=False)]) for e in BeautifulSoup(html, 'html.parser').find_all() if e.find(recursive=False))
        a, b = parts(a), parts(b)
        return sum((a & b).values()) / max(1, sum(a.values()))

    def __call__(self, ref, pred):
        a = self.render(ref)
        ok = '<body' in pred and '</body>' in pred
        b = self.render(pred)
        return {'complete': float(ok), 'layout': self.layout(a, b), 'text': self.text(a, b), 'tree': self.tree(ref, pred)}


if __name__ == '__main__':
    import json, sys
    from sketch import ROOT
    rows = [json.loads(l)['html'] for l in open(sys.argv[1], encoding='utf-8')][:60]
    sc = Scorer(open(f'{ROOT}/src/kit.css', encoding='utf-8').read())
    typo = lambda h: h.replace('이', '아').replace('기', '가')
    cut = lambda h: h[:len(h) * 2 // 3]
    swap = lambda h: h.replace('<button>', '<button class="sub">')
    tests = {'같은 페이지': lambda i: rows[i], '글자 오타': lambda i: typo(rows[i]), '버튼 종류 틀림': lambda i: swap(rows[i]), '2/3에서 끊김': lambda i: cut(rows[i]), '다른 페이지': lambda i: rows[i - 1]}
    for name, f in tests.items():
        r = [sc(rows[i], f(i)) for i in range(len(rows))]
        print(f'{name:10s}', {k: round(float(np.mean([x[k] for x in r])), 3) for k in r[0]})
    sc.close()
