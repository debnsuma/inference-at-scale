#!/usr/bin/env bash
# Runs every script of this chapter, from the repository root:  bash code/01-introduction/run.sh
set -euo pipefail
CHAPTER=01-introduction
source code/lib.sh

run 01_first_generation uv run python code/01-introduction/01_first_generation.py
run 02_prefill_vs_decode uv run python code/01-introduction/02_prefill_vs_decode.py
