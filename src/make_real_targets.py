"""직접 손으로 그릴 평가용 화면 10장과 안내문 PDF를 만든다."""
import base64
import json

import cv2

from metrics import Scorer
from pagegen import PageGen
from sketch import ROOT, Sketcher
from vocab import DOMAINS

sc = Scorer(open(f'{ROOT}/src/kit.css', encoding='utf-8').read())
uri = lambda p: 'data:image/png;base64,' + base64.b64encode(open(p, 'rb').read()).decode()
tmp = f'{ROOT}/손그림/_tmp.png'

# 그리기에 너무 길지 않은 화면을 좁은 것 5장, 넓은 것 5장 고른다
rows, count, blocks = [], {'mobile': 0, 'wide': 0}, {}
seed = 4_000_000
while len(rows) < 10:
    p = PageGen(seed, list(DOMAINS)).build()
    seed += 1
    if not 230 <= len(p['html']) <= 430 or len(p['blocks']) != 2 or count[p['layout']] == 5:
        continue
    if any(blocks.get(b, 0) >= 3 for b in p['blocks']) or sum(r['domain'] == p['domain'] for r in rows):
        continue
    for b in p['blocks']:
        blocks[b] = blocks.get(b, 0) + 1
    count[p['layout']] += 1
    rows.append({'image': f'{len(rows) + 1}.jpg', **p, 'font': '직접 쓴 글씨'})
with open(f'{ROOT}/data/real/metadata.jsonl', 'w', encoding='utf-8') as f:
    f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in rows)

demo = '<body class="mobile"><nav><b>모퉁이커피</b><a>메뉴</a><a>주문</a></nav><section><img class="big"><h1>새로 나온 음료</h1><p>창가 자리를 예약하세요</p><div class="row"><button>예약하기</button><button class="sub">닫기</button></div></section><section><label>시간<select><option>오후 2시</option></select></label><label class="check"><input type="checkbox">알림 받기</label></section></body>'
layout = sc.render(demo, tmp)
left = uri(tmp)
sk = Sketcher(11, [f'{ROOT}/fonts/NanumPenScript-Regular.ttf'])
sk.x_img, sk.photo = True, lambda img: img
cv2.imwrite(tmp, sk.draw(layout))
right = uri(tmp)

html = f'''<style>@page {{ size: A4; margin: 14mm }} body {{ font-family: "Apple SD Gothic Neo"; font-size: 13px; line-height: 1.6 }} h1 {{ font-size: 20px; margin: 0 0 8px }} h2 {{ font-size: 15px; margin: 12px 0 4px }}
.p {{ break-before: page }} .f {{ display: flex; gap: 24px; align-items: flex-start }} .f img {{ height: 400px; border: 1px solid #bbb }} .t {{ height: 122mm; text-align: center }} .t img {{ max-width: 100%; max-height: 108mm; border: 1px solid #999 }} li {{ margin: 2px 0 }}</style>
<h1>손그림 그리는 방법</h1><p>다음 쪽부터 나오는 화면 10장을 종이에 펜으로 따라 그리고 사진을 찍습니다.</p>
<div class="f"><div><b>화면</b><br><img src="{left}"></div><div><b>손그림 예</b><br><img src="{right}"></div></div>
<h2>그리기</h2><ul><li>화면 전체를 큰 네모로 감싸기</li><li>이미지 자리(회색 칸)는 네모 안에 X 표시</li><li>파란 버튼은 테두리 두 줄, 흰 버튼은 테두리 한 줄</li><li>고르는 칸은 오른쪽에 ∨ 표시, 입력칸과 체크박스는 네모</li><li>글자는 그대로 쓰기. 색은 칠하지 않기</li><li>비뚤어도 괜찮음. 자를 쓰지 말고 평소 글씨로 쓰기</li></ul>
<h2>사진</h2><ul><li>한 장에 화면 하나씩, 종이가 다 나오게 위에서 찍기</li><li>파일 이름은 화면 번호로 하기 (1.jpg, 2.jpg …)</li></ul>'''
for i, r in enumerate(rows):
    sc.render(r['html'], tmp)
    html += f'<div class="t {"p" if i % 2 == 0 else ""}"><b>{i + 1}번</b><br><img src="{uri(tmp)}"></div>'
sc.page.set_content(html)
sc.page.pdf(path=f'{ROOT}/손그림/손그림_안내.pdf', prefer_css_page_size=True, print_background=True)
sc.close()
import os
os.remove(tmp)
print([(r['image'], r['layout'], r['domain'], r['blocks']) for r in rows])
