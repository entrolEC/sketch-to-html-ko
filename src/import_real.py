"""손그림/ 폴더의 휴대폰 사진을 평가용으로 옮긴다. 방향과 크기를 맞추고 위치 같은 부가정보는 지운다.
예) python src/import_real.py 손그림 data/real"""
import os
import re
import subprocess
import sys
import tempfile

from photo import load_photo

src, dst = sys.argv[1:3]
done = []
with tempfile.TemporaryDirectory() as tmp:
    for f in sorted(os.listdir(src)):
        m = re.fullmatch(r'(\d+)\.(jpe?g|png|heic)', f, re.I)
        if not m:
            continue
        path = f'{src}/{f}'
        if m[2].lower() == 'heic':   # 아이폰 사진 형식은 맥 기본 도구로 바꾼다
            path = f'{tmp}/{m[1]}.jpg'
            subprocess.run(['sips', '-s', 'format', 'jpeg', f'{src}/{f}', '--out', path], check=True, capture_output=True)
        img = load_photo(path)
        img.info.clear()
        img.save(f'{dst}/{int(m[1])}.jpg', quality=92)
        done.append((int(m[1]), img.size))
print(len(done), '장', sorted(done))
print('빠진 번호', sorted(set(range(1, 11)) - {n for n, _ in done}))
