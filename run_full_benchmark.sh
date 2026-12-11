#!/bin/sh
set -eu

python3 -m pytest tests/ -v
python3 benchmarks/run_all.py --seeds 40 --output results/
for f in examples/*.py; do
  python3 "$f"
done
echo "All tests, benchmarks (3360 episodes), figures, and examples completed."
