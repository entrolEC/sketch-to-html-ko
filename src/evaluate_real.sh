#!/bin/zsh
# 직접 그린 손그림 10장으로 학습 전후 모델을 평가한다
cd "$(dirname "$0")/.."
set -e
.venv-train/bin/python src/import_real.py 손그림 data/real
.venv-train/bin/python src/generate.py --data data/real --n 10 --out results/lora_real.jsonl --adapter adapters/main
.venv-train/bin/python src/generate.py --data data/real --n 10 --out results/base_real.jsonl --detail
.venv/bin/python src/evaluate.py results/base_real.jsonl results/lora_real.jsonl
