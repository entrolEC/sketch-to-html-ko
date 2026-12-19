# 손그림 화면 설계를 HTML로 바꾸는 한국어 VLM

시각지능 학습 기말 프로젝트. 손으로 그린 화면 사진을 넣으면 HTML을 생성함.
`Qwen3-VL-2B-Instruct`(4비트)를 직접 만든 한국어 손그림 데이터로 LoRA 학습함.

![손그림 예시](docs/samples.jpg)

## 데이터셋과 가중치

[Releases](https://github.com/entrolEC/sketch-to-html-ko/releases/tag/v1.0)에서 내려받아 저장소 폴더에 풂

| 파일 | 내용 |
|---|---|
| `data.zip` | 손그림 사진(JPG)과 정답 HTML 2,700쌍 |
| `adapter.zip` | LoRA 가중치 |

| 구분 | 장수 | 분야 | 글씨체 |
|---|---|---|---|
| `train` | 2,400 | 12개 | 6종 |
| `val` | 100 | 12개 | 6종 |
| `test_seen` | 100 | 학습과 같음 | 학습과 같음 |
| `test_unseen` | 100 | 새 분야 3개 | 새 글씨체 2종 |

각 폴더의 `metadata.jsonl` 한 줄이 사진 한 장임. `image`는 파일 이름, `html`은 정답, `domain`은 분야, `layout`은 화면 폭(`mobile` 390px, `wide` 800px), `blocks`는 사용한 블록, `font`는 글꼴

## 설치 (Apple Silicon Mac)

```
python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt
python3.11 -m venv .venv-train && .venv-train/bin/pip install -r requirements-train.txt
.venv-train/bin/hf download mlx-community/Qwen3-VL-2B-Instruct-4bit --local-dir models/qwen3-vl-2b-4bit
```

`fonts/`에 Google Fonts의 손글씨 글꼴 8종을 넣음: Nanum Pen Script, Nanum Brush Script, Gaegu, Gamja Flower, Single Day, East Sea Dokdo, Hi Melody, Poor Story

## 실행 순서

```
.venv/bin/python src/build_dataset.py --split test_unseen --n 100
.venv/bin/python src/build_dataset.py --split test_seen --n 100
.venv/bin/python src/build_dataset.py --split val --n 100
.venv/bin/python src/build_dataset.py --split train --n 2400
.venv/bin/python src/to_chat.py data
src/train.sh                                          # 1,200장에서 마친 가중치를 adapters/main에 사용
src/evaluate_all.sh                                   # 학습 전후 비교
.venv-train/bin/python src/demo.py --adapter adapters/main   # http://localhost:8765
```

## 파일

| 파일 | 내용 |
|---|---|
| `src/vocab.py`, `src/pagegen.py`, `src/kit.css` | 분야별 문구, HTML 생성, 공통 스타일 |
| `src/sketch.py` | 요소 위치를 읽어 손그림으로 그림 |
| `src/build_dataset.py`, `src/to_chat.py` | 데이터셋 제작, 학습 형식 변환 |
| `src/train.sh` | LoRA 학습 |
| `src/generate.py`, `src/metrics.py`, `src/evaluate.py` | 생성, 채점 |
| `src/demo.py`, `src/demo.html` | 데모 |

## 사용한 모델과 글꼴

- 모델: [mlx-community/Qwen3-VL-2B-Instruct-4bit](https://huggingface.co/mlx-community/Qwen3-VL-2B-Instruct-4bit) (Apache-2.0)
- 손글씨 글꼴: [Google Fonts](https://github.com/google/fonts) (SIL Open Font License)
