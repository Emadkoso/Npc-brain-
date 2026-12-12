#!/bin/sh
set -eu

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cd "$SCRIPT_DIR"

export PYTHONPATH="${SCRIPT_DIR}${PYTHONPATH:+:$PYTHONPATH}"

echo "[1/4] Building the native C++ core..."
make -C sentience/core/native

echo "[2/4] Running SENTIENCE pytest suite..."
python3 -m pytest tests/ -v

echo "[3/4] Running SENTIENCE full benchmark (python3 -m benchmarks.run_all)..."
mkdir -p results
python3 -m benchmarks.run_all --seeds 40 --output results/

echo "[4/4] Running SENTIENCE examples..."
for f in examples/python/*.py; do
  echo "  -> $f"
  python3 "$f"
done

echo "Native build, tests, benchmarks (3360 episodes), figures, and examples completed."
