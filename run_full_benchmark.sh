#!/bin/sh
set -eu

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cd "$SCRIPT_DIR"

export PYTHONPATH="${SCRIPT_DIR}${PYTHONPATH:+:$PYTHONPATH}"

echo "[1/3] Running SENTIENCE pytest suite..."
python3 -m pytest tests/ -v

echo "[2/3] Running SENTIENCE full benchmark (python3 -m benchmarks.run_all)..."
mkdir -p results
python3 -m benchmarks.run_all --seeds 40 --output results/

echo "[3/3] Running SENTIENCE examples..."
for f in examples/*.py; do
  echo "  -> $f"
  python3 "$f"
done

echo "All tests, benchmarks (3360 episodes), figures, and examples completed."
