"""손그림-HTML 쌍을 만든다.  예) python src/build_dataset.py --split train --n 4000"""
import argparse
import json
import os
from multiprocessing import Pool

import cv2
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

from pagegen import PageGen
from sketch import EXTRACT, FONTS, ROOT, Sketcher
from vocab import TEST_DOMAINS, TRAIN_DOMAINS

CSS = open(f'{ROOT}/src/kit.css', encoding='utf-8').read()
# 시드 구간을 나눠서 같은 페이지가 두 split에 들어가지 않게 한다
SPLITS = {'train': (0, TRAIN_DOMAINS), 'val': (1_000_000, TRAIN_DOMAINS), 'test_seen': (2_000_000, TRAIN_DOMAINS), 'test_unseen': (3_000_000, TEST_DOMAINS)}
TEST_FONTS = ('HiMelody', 'PoorStory')   # 평가 전용 글씨체
squeeze = lambda s: ''.join(s.split())


def start(fonts):
    global page, FONT_LIST
    FONT_LIST = fonts
    pw = sync_playwright().start()
    page = pw.chromium.launch(channel='chrome', headless=True).new_page()


def full_page(body):
    return f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><style>{CSS}</style></head>{body}</html>'


def expected_text(html):
    d = BeautifulSoup(html, 'html.parser')
    return sorted(squeeze(d.get_text()) + ''.join(squeeze(e['placeholder']) for e in d.select('[placeholder]')))


def make(job):
    seed, domains, folder = job
    p = PageGen(seed, domains).build()
    page.set_viewport_size({'width': 390 if p['layout'] == 'mobile' else 800, 'height': 600})
    page.set_content(full_page(p['html']))
    layout = page.evaluate(EXTRACT)
    # 정답의 글자가 그림에 모두 그려졌는지, 화면 밖으로 나간 것이 없는지 검사한다
    drawn = sorted(squeeze(''.join(i['s'] for i in layout['items'] if i['k'] == 'text')))
    if drawn != expected_text(p['html']):
        return seed, 'text', None
    if any(i['b'][0] + i['b'][2] > layout['w'] + 1 for i in layout['items']):
        return seed, 'overflow', None
    name = f'{seed:07d}.jpg'
    sk = Sketcher(seed, FONT_LIST)
    img = sk.draw(layout)
    cv2.imwrite(f'{folder}/{name}', img, [cv2.IMWRITE_JPEG_QUALITY, int(sk.r.integers(70, 95))])
    return seed, 'ok', {'image': name, **p, 'size': [img.shape[1], img.shape[0]], 'font': os.path.basename(sk.font)}


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('--split', choices=SPLITS, required=True)
    a.add_argument('--n', type=int, required=True)
    a.add_argument('--out', default=f'{ROOT}/data')
    a.add_argument('--fonts', nargs='*')
    a.add_argument('--workers', type=int, default=4)
    a = a.parse_args()
    base, domains = SPLITS[a.split]
    unseen = a.split == 'test_unseen'
    fonts = a.fonts or [f for f in FONTS if os.path.basename(f).startswith(TEST_FONTS) == unseen]
    folder = f'{a.out}/{a.split}'
    os.makedirs(folder, exist_ok=True)
    bad, n = {}, 0
    # 이미 만든 다른 split과 같은 페이지는 제외한다
    seen = {json.loads(l)['html'] for s in SPLITS if s != a.split and os.path.exists(f'{a.out}/{s}/metadata.jsonl')
            for l in open(f'{a.out}/{s}/metadata.jsonl', encoding='utf-8')}
    with Pool(a.workers, start, (fonts,)) as pool, open(f'{folder}/metadata.jsonl', 'w', encoding='utf-8') as f:
        for seed, state, row in pool.imap(make, ((base + i, domains, folder) for i in range(a.n)), chunksize=8):
            if row and row['html'] in seen:
                os.remove(f'{folder}/{row["image"]}')
                state, row = 'duplicate', None
            if row:
                seen.add(row['html'])
                f.write(json.dumps(row, ensure_ascii=False) + '\n')
                n += 1
            else:
                bad.setdefault(state, []).append(seed)
    print(f'{a.split}: {n}개 저장, 제외 {({k: len(v) for k, v in bad.items()})}', {k: v[:5] for k, v in bad.items()})
