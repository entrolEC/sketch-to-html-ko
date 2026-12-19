#!/bin/zsh
# 학습 전후 모델로 평가 데이터를 생성하고 채점한다. 채점은 다음 생성이 도는 동안 같이 한다
cd "$(dirname "$0")/.."
set -e
jobs_=()
for run in lora_unseen base_unseen lora_seen base_seen; do
  if [[ $run == lora* ]]; then opt=(--adapter adapters/main); else opt=(--detail); fi
  .venv-train/bin/python src/generate.py --data data/test_${run#*_} --n 100 --out results/$run.jsonl $opt
  .venv/bin/python src/evaluate.py results/$run.jsonl & jobs_+=($!)
done
for j in $jobs_; do wait $j; done
