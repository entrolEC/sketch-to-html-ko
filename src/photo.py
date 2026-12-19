"""휴대폰 사진을 학습 때와 비슷한 크기로 맞춘다."""
from PIL import Image, ImageOps


def load_photo(src, max_pixels=900_000):
    img = ImageOps.exif_transpose(Image.open(src)).convert('RGB')  # 세로로 찍은 사진 방향 바로잡기
    k = (max_pixels / (img.width * img.height)) ** 0.5
    return img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS) if k < 1 else img
