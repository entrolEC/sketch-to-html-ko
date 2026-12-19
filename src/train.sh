#!/bin/zsh
# LoRA 학습. 2,400장을 한 바퀴 학습하고 400번마다 검증과 저장을 한다
cd "$(dirname "$0")/.."
exec .venv-train/bin/python -m mlx_vlm.train --model models/qwen3-vl-2b-4bit --data data/chat --algorithm sft --train-on-completions \
  --batch-size 1 --gradient-accumulation-steps 4 --grad-checkpoint --iters 2400 \
  --learning-rate 1e-4 --lr-schedule cosine_decay --warmup-steps 20 --min-learning-rate 1e-5 \
  --lora-rank 16 --lora-alpha 32 --max-seq-length 2560 --cache-size 4 --max-memory-gb 20 --seed 0 \
  --steps-per-report 20 --steps-per-eval 400 --val-batches 40 --steps-per-save 400 \
  --adapter-file adapters/main/weights.safetensors --progress-file results/train_progress.jsonl "$@"
