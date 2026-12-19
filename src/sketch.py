"""브라우저가 계산한 요소 위치를 읽어 손그림처럼 다시 그린다."""
import glob
import os
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = sorted(glob.glob(f'{ROOT}/fonts/*.[to]tf'))

# 페이지에서 그릴 도형과 글자(줄 단위)를 꺼내는 스크립트
EXTRACT = r"""() => {
  const out = [], box = r => [r.left + scrollX, r.top + scrollY, r.width, r.height];
  for (const e of document.body.querySelectorAll('*')) {
    const t = e.tagName.toLowerCase(), b = box(e.getBoundingClientRect());
    let k = null;
    if (['nav', 'footer', 'li', 'img', 'select', 'textarea', 'td', 'th'].includes(t)) k = t;
    else if (t === 'button') k = e.classList.contains('sub') ? 'sub' : 'button';
    else if (t === 'input') k = e.type === 'checkbox' ? 'check' : 'input';
    else if (e.classList.contains('card')) k = 'card';
    else if (e.classList.contains('tabs')) k = 'tabs';
    else if (e.classList.contains('on')) k = 'on';
    if (k) out.push({k, b});
    if (e.placeholder) out.push({k: 'text', s: e.placeholder, size: 16, bold: false, b: [b[0] + 12, b[1] + 9, Math.min(b[2] - 24, e.placeholder.length * 14), 24]});
    if (t === 'select') out.push({k: 'text', s: e.options[0].text, size: 16, bold: false, b: [b[0] + 12, b[1] + 9, e.options[0].text.length * 14, 24]});
  }
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), r = document.createRange();
  for (let n; n = w.nextNode();) {
    if (!n.data.trim() || n.parentElement.tagName === 'OPTION') continue;
    const st = getComputedStyle(n.parentElement), lines = [];
    for (let i = 0; i < n.length; i++) {
      r.setStart(n, i); r.setEnd(n, i + 1);
      const c = r.getBoundingClientRect(), last = lines[lines.length - 1];
      if (last && Math.abs(last.y - c.top) < 4) { last.s += n.data[i]; last.r = Math.max(last.r, c.right); }
      else lines.push({s: n.data[i], x: c.left, y: c.top, r: c.right, h: c.height});
    }
    for (const l of lines) if (l.s.trim())
      out.push({k: 'text', s: l.s.trim(), size: parseFloat(st.fontSize), bold: +st.fontWeight >= 600, b: [l.x + scrollX, l.y + scrollY, l.r - l.x, l.h]});
  }
  return {items: out, w: document.body.offsetWidth, h: document.body.offsetHeight, over: document.documentElement.scrollWidth - Math.max(innerWidth, document.body.offsetWidth)};
}"""


@lru_cache(512)
def load_font(path, size):
    return ImageFont.truetype(path, size)


class Sketcher:
    def __init__(self, seed, fonts=None):
        self.r = np.random.default_rng(seed)
        self.font = str(self.r.choice(fonts or FONTS))
        self.wob = self.r.uniform(0.6, 1.5)       # 선이 흔들리는 정도
        self.pen = self.r.uniform(2.0, 3.4)       # 펜 굵기
        self.x_img = self.r.random() < 0.75       # 이미지 자리를 X로 그릴지 산 그림으로 그릴지

    # ---- 선과 도형 ----
    def line(self, x0, y0, x1, y1, w=None):
        p0, p1 = np.array([x0, y0], float), np.array([x1, y1], float)
        length = np.hypot(*(p1 - p0))
        if length < 1:
            return
        d = (p1 - p0) / length
        # 끝점이 조금 어긋나거나 지나가게 한다
        p0 = p0 - d * self.r.normal(0, 2.0) * self.wob + self.r.normal(0, 1.2, 2) * self.wob
        p1 = p1 + d * self.r.normal(1, 2.5) * self.wob + self.r.normal(0, 1.2, 2) * self.wob
        n = max(3, int(length / 10))
        t = np.linspace(0, 1, n)
        k = max(3, int(length / 90) + 2)
        bend = np.interp(t, np.linspace(0, 1, k), self.r.normal(0, min(3.5, 0.5 + length * 0.006), k) * self.wob)
        bend = np.convolve(np.pad(bend, 2, 'edge'), np.ones(5) / 5, 'valid')
        pts = p0 + (p1 - p0) * t[:, None] + np.array([-d[1], d[0]]) * bend[:, None]
        th = max(1, int(round((w or self.pen) + self.r.normal(0, 0.3))))
        press = np.interp(t, np.linspace(0, 1, k), self.r.uniform(185, 255, k))   # 필압에 따라 진하기가 서서히 변한다
        for a in range(0, n - 1, 3):
            cv2.polylines(self.ink, [np.round(pts[a:a + 4] * 16).astype(np.int32)], False, int(press[a]), th, cv2.LINE_AA, 4)

    def rect(self, x, y, w, h, pen=None):
        for a in [(x, y, x + w, y), (x + w, y, x + w, y + h), (x + w, y + h, x, y + h), (x, y + h, x, y)]:
            self.line(*a, pen)

    def picture(self, x, y, w, h):
        self.rect(x, y, w, h)
        if self.x_img:
            self.line(x, y, x + w, y + h)
            self.line(x + w, y, x, y + h)
        else:
            pts = [(0, .85), (.3, .4), (.5, .7), (.7, .3), (1, .85)]
            for (a, b), (c, d) in zip(pts, pts[1:]):
                self.line(x + a * w, y + b * h, x + c * w, y + d * h)
            cv2.circle(self.ink, (int(x + w * .2), int(y + h * .25)), int(min(w, h) * .09), 235, int(self.pen), cv2.LINE_AA)

    # ---- 글자 ----
    def text(self, s, x, y, w, h, size, bold):
        natural = load_font(self.font, 100).getlength(s) / 100
        # 원래 자리의 폭에 맞춰 글자 크기를 정하되 너무 커지거나 작아지지 않게 한다
        fs = np.clip(w * self.r.uniform(0.9, 1.04) / max(natural, 0.1), size, size * 1.6)
        font = load_font(self.font, max(8, int(round(fs))))
        asc, desc = font.getmetrics()
        cx, base = x + max(0, (w - font.getlength(s)) / 2) * self.r.uniform(0, 1), y + h / 2 + (asc - desc) / 2
        tilt = self.r.normal(0, 0.008)
        x0 = cx
        for ch in s:
            adv = font.getlength(ch)
            if ch != ' ':
                g = Image.new('L', (int(adv) + 12, asc + desc + 12), 0)
                ImageDraw.Draw(g).text((6, 6), ch, 255, font=font, stroke_width=1 if bold and fs >= 36 else 0)   # 작은 글씨를 굵게 하면 뭉개진다
                g = np.asarray(g.rotate(self.r.normal(0, 2.2), Image.BILINEAR))
                gx, gy = int(cx - 6 + self.r.normal(0, 0.5)), int(base - asc - 6 + (cx - x0) * tilt + self.r.normal(0, 0.8))
                y0, y1, xa, xb = max(gy, 0), min(gy + g.shape[0], self.ink.shape[0]), max(gx, 0), min(gx + g.shape[1], self.ink.shape[1])
                if y1 > y0 and xb > xa:
                    part = self.ink[y0:y1, xa:xb]
                    np.maximum(part, g[y0 - gy:y1 - gy, xa - gx:xb - gx], out=part)
            cx += adv * self.r.uniform(0.97, 1.04)

    # ---- 종이와 촬영 효과 ----
    def paper(self, h, w):
        base = np.array(self.r.choice([[252, 252, 252], [240, 248, 251], [232, 243, 248], [246, 246, 244]]), np.float32)
        img = np.ones((h, w, 3), np.float32) * base
        kind, gap = self.r.choice(['blank', 'line', 'grid'], p=[.6, .2, .2]), int(self.r.integers(34, 56))
        color = np.array([225, 205, 185], np.float32)
        if kind != 'blank':
            img[gap::gap] = color
        if kind == 'grid':
            img[:, gap::gap] = color
        return img + self.r.normal(0, 1.5, (h, w, 1)).astype(np.float32)

    def photo(self, img):
        h, w = img.shape[:2]
        pad = int(min(h, w) * 0.05)
        desk = np.array(self.r.choice([[70, 95, 130], [120, 120, 120], [180, 190, 200], [60, 60, 65]]), np.float32)
        big = np.ones((h + 2 * pad, w + 2 * pad, 3), np.float32) * desk
        src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
        dst = src + pad + self.r.uniform(-0.7, 0.7, (4, 2)).astype(np.float32) * pad
        m = cv2.getPerspectiveTransform(src, dst)
        size = (big.shape[1], big.shape[0])
        mask = cv2.warpPerspective(np.ones((h, w), np.float32), m, size)[..., None]
        big = big * (1 - mask) + cv2.warpPerspective(img, m, size) * mask
        yy, xx = np.mgrid[0:size[1], 0:size[0]].astype(np.float32)
        a = self.r.uniform(0, 2 * np.pi)
        g = (np.cos(a) * xx / size[0] + np.sin(a) * yy / size[1])
        light = 1 - self.r.uniform(0.08, 0.35) * (g - g.min()) / (np.ptp(g) + 1e-6)
        big = big * light[..., None] * (1 + self.r.normal(0, 0.03, 3).astype(np.float32))
        big = cv2.GaussianBlur(big, (0, 0), self.r.uniform(0.3, 0.9))
        return big + self.r.normal(0, self.r.uniform(1, 5), big.shape).astype(np.float32)

    def draw(self, page, max_pixels=900_000):
        s = 2.0 if page['w'] < 500 else 1.7
        m = int(34 * s)
        W, H = int(page['w'] * s) + 2 * m, int(page['h'] * s) + 2 * m
        self.ink = np.zeros((H, W), np.uint8)
        self.rect(m - 8, m - 8, W - 2 * m + 16, H - 2 * m + 16)
        for it in page['items']:
            x, y, w, h = [v * s for v in it['b']]
            x, y, k = x + m, y + m, it['k']
            if k == 'text':
                self.text(it['s'], x, y, w, h, it['size'] * s, it['bold'])
            elif k in ('nav', 'li', 'tabs'):
                self.line(x, y + h, x + w, y + h)
            elif k == 'footer':
                self.line(x, y, x + w, y)
            elif k == 'on':
                self.line(x, y + h - 2, x + w, y + h - 2, self.pen * 2.2)
            elif k == 'img':
                self.picture(x, y, w, h)
            elif k == 'button':   # 주 버튼은 테두리를 두 번 그린다
                self.rect(x, y, w, h, self.pen * 1.3)
                self.rect(x + 5, y + 5, w - 10, h - 10)
            else:
                self.rect(x, y, w, h)
                if k == 'select':
                    cx, cy, q = x + w - 22 * s, y + h / 2, 6 * s
                    self.line(cx - q, cy - q / 2, cx, cy + q / 2)
                    self.line(cx, cy + q / 2, cx + q, cy - q / 2)
        grain = cv2.GaussianBlur(self.r.uniform(0.55, 1.25, (H, W)).astype(np.float32), (0, 0), 0.8)
        alpha = np.clip(self.ink.astype(np.float32) / 255 * grain, 0, 1)[..., None] * self.r.uniform(0.8, 1.0)
        color = np.array(self.r.choice([[35, 35, 35], [120, 60, 25], [80, 80, 85], [25, 20, 20]]), np.float32)
        img = self.paper(H, W) * (1 - alpha) + color * alpha
        if self.r.random() < 0.5:
            img = self.photo(img)
        img = np.clip(img, 0, 255).astype(np.uint8)
        f = min(1, (max_pixels / (img.shape[0] * img.shape[1])) ** 0.5)
        return cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else img
