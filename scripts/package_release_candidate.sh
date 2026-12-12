#!/usr/bin/env sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
OUT="$ROOT/dist/sentience-1.5.0"

rm -rf "$OUT"
mkdir -p "$OUT"

tar \
  --exclude='*/build/*' \
  --exclude='*/build' \
  --exclude='*/bin/*' \
  --exclude='*/bin' \
  --exclude='*/obj/*' \
  --exclude='*/obj' \
  --exclude='*/__pycache__/*' \
  --exclude='*/__pycache__' \
  --exclude='*/.pytest_cache/*' \
  --exclude='*/.pytest_cache' \
  --exclude='*.pyc' \
  --exclude='*.pyo' \
  --exclude='*.tmp' \
  -C "$ROOT" \
  -cf - \
  archive docs examples sentience scripts CHANGELOG.md LICENSE NOTICE Makefile README.md pyproject.toml release/manifest.json |
  tar -C "$OUT" -xf -

printf 'Release package prepared at %s\n' "$OUT"
