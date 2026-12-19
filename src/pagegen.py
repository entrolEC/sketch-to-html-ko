"""한국어 웹페이지를 블록 단위로 조합해서 HTML을 만든다."""
import random
from vocab import *


class PageGen:
    def __init__(self, seed, domains):
        self.r = random.Random(seed)
        self.domain = self.r.choice(domains)
        self.brand, self.menu, self.titles, self.descs, self.items, self.notices, self.stats = DOMAINS[self.domain]
        self.mobile = self.r.random() < 0.5
        self.used = set()

    def pick(self, pool):
        """한 페이지 안에서 같은 문구가 되풀이되지 않게 고른다."""
        left = [x for x in pool if x not in self.used] or list(pool)
        x = self.r.choice(left)
        self.used.add(x)
        return x

    def item(self):
        name = self.pick(self.items)
        return f'{self.r.choice(ADJ)} {name}' if self.r.random() < 0.4 else name

    def price(self):
        return f'{self.r.randrange(10, 990) * 100:,}원'

    def date(self):
        return f'{self.r.randint(1, 12)}월 {self.r.randint(1, 28)}일'

    def buttons(self, p_sub=0.35):
        b = f'<button>{self.pick(BUTTONS)}</button>'
        if self.r.random() < p_sub:
            b = f'<div class="row">{b}<button class="sub">{self.pick(SUB_BUTTONS)}</button></div>'
        return b

    # ---- 블록 ----
    def nav(self):
        n = self.r.randint(1, 3) if self.mobile else self.r.randint(2, 5)
        links = ''.join(f'<a>{m}</a>' for m in self.r.sample(self.menu, n))
        return f'<nav><b>{self.r.choice(self.brand)}</b>{links}</nav>'

    def hero(self):
        img = '<img class="big">' if self.r.random() < 0.45 else ''
        c = ' class="center"' if self.r.random() < 0.5 else ''
        return f'<section{c}>{img}<h1>{self.pick(self.titles)}</h1><p>{self.pick(self.descs)}</p>{self.buttons(0.5)}</section>'

    def form(self):
        title, submit = self.r.choice(FORMS)
        rows = [f'<label>{a}<input placeholder="{b}"></label>' for a, b in self.r.sample(FIELDS, self.r.randint(2, 4))]
        if self.r.random() < 0.4:
            a, b = self.r.choice(SELECTS)
            rows.insert(self.r.randint(0, len(rows)), f'<label>{a}<select><option>{b}</option></select></label>')
        if self.r.random() < 0.3:
            a, b = self.r.choice(AREAS)
            rows.append(f'<label>{a}<textarea placeholder="{b}"></textarea></label>')
        if self.r.random() < 0.5:
            rows.append(f'<label class="check"><input type="checkbox">{self.r.choice(CHECKS)}</label>')
        btn = f'<button>{submit}</button>'
        if self.r.random() < 0.4:
            btn = f'<div class="row">{btn}<button class="sub">{self.pick(SUB_BUTTONS)}</button></div>'
        return f'<section><h2>{title}</h2>{"".join(rows)}{btn}</section>'

    def cards(self):
        cols = self.r.choice([1, 2]) if self.mobile else self.r.choice([2, 3, 4])
        n = cols * (self.r.choice([1, 2]) if cols <= 2 else 1)
        img, desc, btn = self.r.random() < 0.6, self.r.choice(['price', 'text', 'none']), self.r.random() < 0.35
        out = []
        for _ in range(max(n, 2)):
            c = '<img>' if img else ''
            c += f'<h3>{self.item()}</h3>'
            if desc == 'price':
                c += f'<p>{self.price()}</p>'
            elif desc == 'text' and cols <= 3:
                c += f'<p>{self.pick(self.descs)}</p>'
            if btn:
                c += f'<button>{self.r.choice(BUTTONS[:3] + ["담기"])}</button>'
            out.append(f'<div class="card">{c}</div>')
        body = ''.join(out)
        if cols > 1:
            body = f'<div class="cols{cols}">{body}</div>'
        return f'<section><h2>{self.pick(self.titles)}</h2>{body}</section>'

    def list(self):
        right = self.r.choice(['date', 'price', 'none'])
        src = self.items if right == 'price' else self.notices
        rows = []
        for _ in range(self.r.randint(3, 5)):
            s = {'date': f'<span>{self.date()}</span>', 'price': f'<span>{self.price()}</span>', 'none': ''}[right]
            rows.append(f'<li>{self.pick(src)}{s}</li>')
        title = self.r.choice(['공지사항', '최근 소식', '자주 묻는 질문', '안내']) if src is self.notices else self.r.choice(['가격표', '주문 내역', '목록'])
        return f'<section><h2>{title}</h2><ul>{"".join(rows)}</ul></section>'

    def table(self):
        kinds = [('이름', lambda: self.pick(NAMES)), ('항목', self.item), ('날짜', self.date), ('상태', lambda: self.r.choice(STATUS)), ('금액', self.price)]
        cols = sorted(self.r.sample(range(5), 3 if self.mobile else self.r.randint(3, 5)))
        head = ''.join(f'<th>{kinds[c][0]}</th>' for c in cols)
        rows = ''.join('<tr>' + ''.join(f'<td>{kinds[c][1]()}</td>' for c in cols) + '</tr>' for _ in range(self.r.randint(2, 4)))
        return f'<section><h2>{self.r.choice(["예약 현황", "신청 목록", "이용 내역", "일정표"])}</h2><table><tr>{head}</tr>{rows}</table></section>'

    def statrow(self):
        n = 2 if self.mobile else self.r.randint(2, 4)
        c = ''.join(f'<div class="card stat"><b>{self.r.randint(1, 99) if u in ("%", "점", "도") else format(self.r.randint(1, 2500), ",")}{u}</b><p>{k}</p></div>'
                    for k, u in self.r.sample(self.stats, n))
        return f'<section><div class="cols{n}">{c}</div></section>'

    def search(self):
        return f'<section><div class="row"><input placeholder="{self.r.choice(["검색어를 입력하세요", "이름으로 찾기", "무엇을 찾으세요"])}"><button>검색</button></div></section>'

    def split(self):
        text = f'<div><h2>{self.pick(self.titles)}</h2><p>{self.pick(self.descs)}</p>{self.buttons(0.2)}</div>'
        parts = ['<img class="big">', text]
        self.r.shuffle(parts)
        return f'<section><div class="cols2">{"".join(parts)}</div></section>'

    def tabs(self):
        t = self.r.choice(TABS)
        on = self.r.randrange(len(t))
        return '<section><div class="tabs">' + ''.join(f'<a class="on">{x}</a>' if i == on else f'<a>{x}</a>' for i, x in enumerate(t)) + '</div></section>'

    def footer(self):
        return f'<footer>{self.r.choice([f"{self.brand[0]} 고객센터 1588-{self.r.randint(1000, 9999)}", "이용약관 개인정보처리방침", "평일 9시부터 18시까지"])}</footer>'

    def build(self):
        pool = {'hero': 3, 'form': 3, 'cards': 4, 'list': 3, 'table': 2, 'statrow': 2, 'search': 2, 'tabs': 1}
        if not self.mobile:
            pool['split'] = 2
        blocks, n = [], self.r.choice([1, 2, 2, 3])
        # 탭이나 검색창만 있는 페이지는 너무 단순해서 본문 블록을 하나 더 넣는다
        while len(blocks) < n or set(blocks) <= {'tabs', 'search'}:
            b = self.r.choices(list(pool), list(pool.values()))[0]
            pool.pop(b)
            blocks.append(b)
        # 화면에서 자연스러운 순서: 큰 제목은 위, 탭과 검색은 본문 앞
        blocks.sort(key=lambda b: {'hero': 0, 'search': 1, 'tabs': 2}.get(b, 3))
        body = [getattr(self, b)() for b in blocks]
        if self.r.random() < 0.8:
            body.insert(0, self.nav())
        if self.r.random() < 0.35:
            body.append(self.footer())
        cls = 'mobile' if self.mobile else 'wide'
        return {'html': f'<body class="{cls}">\n' + '\n'.join(body) + '\n</body>', 'domain': self.domain, 'layout': cls, 'blocks': blocks}


if __name__ == '__main__':
    import collections
    pages = [PageGen(i, TRAIN_DOMAINS).build() for i in range(2000)]
    size = sorted(len(p['html']) for p in pages)
    print('예시:\n' + pages[3]['html'])
    print('글자 수 중앙값/95%/최대:', size[1000], size[1900], size[-1], '| 중복 HTML:', 2000 - len({p['html'] for p in pages}))
    print(collections.Counter(b for p in pages for b in p['blocks']))
