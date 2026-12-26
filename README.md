# Inference at Scale

**Read the book: <https://debnsuma.github.io/inference-at-scale/>** ([PDF](https://debnsuma.github.io/inference-at-scale/Inference-at-Scale.pdf))

LLM inference at scale, from first principles. A book with code you can run: every idea is
explained with a diagram, the maths behind it, and a short script that measures it on a real GPU.

The book starts from a single request and one GPU, and works up to serving many users across
many machines. Each chapter answers one question, and each script prints one result.

## What is here

| Chapter | Question it answers | Code |
|---|---|---|
| 1. Inference at scale: an introduction | What happens between a prompt and its answer, and what do users feel? | [code/01-introduction](code/01-introduction) |
| 2. The KV cache | Why is generation not hopelessly slow, and what does the fix cost? | [code/02-kv-cache](code/02-kv-cache) |

## The book

The book lives in `book/` and is built from the code and the measured results, so the two cannot
drift apart. Code listings are read from the scripts with their real line numbers, and every
number and chart is read from `results/`. Where a diagram sits beside a listing, selecting a
block highlights the lines that implement it.

```bash
make book      # needs Quarto, and Chrome or Chromium for the PDF
```

It writes the site and a PDF of the whole book to `book/_book/`. Open `book/_book/index.html`
in a browser to read it. The diagrams are also written to `figures/` as SVG files.

Its companion, [Distributed Training at Scale](https://github.com/debnsuma/distributed-training-at-scale),
covers how the model is trained in the first place.

## Quick start

You need a machine with an NVIDIA GPU, Linux, and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/debnsuma/inference-at-scale.git
cd inference-at-scale
make setup     # uv sync: creates .venv and installs the pinned packages
make check     # prints the GPU, memory and versions this machine has
make test      # fast checks, no GPU and no download needed
make run       # runs every script of every chapter
make book      # rebuilds the book from the code and the results
```

The first script that uses a real model downloads it once (about 4 GB). No account or token
is needed. Results are written to `results/<your-gpu>/` as JSON.

To run one script:

```bash
uv run python code/02-kv-cache/03_latency_benchmark.py
```

To use a different model, set `IAS_MODEL`. Any decoder-only model on the Hugging Face Hub with
standard attention works:

```bash
IAS_MODEL=Qwen/Qwen3-4B uv run python code/02-kv-cache/03_latency_benchmark.py
```

## The scripts

**Chapter 1**

| Script | What it shows |
|---|---|
| `01_first_generation.py` | Generates an answer token by token and reports time to first token and time per output token |
| `02_prefill_vs_decode.py` | Reading the prompt and writing the answer are two different workloads |

**Chapter 2**

| Script | What it shows | Needs |
|---|---|---|
| `tiny_gpt.py` | A complete decoder-only transformer with an optional KV cache, short enough to read in one sitting | |
| `01_naive_loop.py` | The generation loop redoing work it has already done | CPU |
| `02_cache_equivalence.py` | With and without the cache the output is identical, for a fraction of the work | CPU |
| `03_latency_benchmark.py` | Per-token latency of a real model, with and without the cache | GPU |
| `04_cache_memory.py` | The memory formula, checked against the real cache tensors | GPU |
| `05_serving_capacity.py` | How many concurrent users fit on this machine | GPU |

## Tested on

Every script in this repository is run on both machines below before it is published.
The measured results for each are in [results/](results).

| | NVIDIA A100 server | NVIDIA DGX Spark |
|---|---|---|
| GPU | 8 x A100-SXM4 80 GB (scripts use one) | GB10 |
| Memory | 80 GB per GPU | 128 GB shared between CPU and GPU |
| CPU architecture | x86_64 | aarch64 |
| OS | Ubuntu 24.04 | Ubuntu 24.04 |
| Python, PyTorch | 3.12, 2.16 (CUDA 13) | 3.12, 2.16 (CUDA 13) |

The same `uv.lock` installs on both.

## The model

The examples use [Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B): recent, openly licensed,
small enough for any GPU, and built from the standard blocks the book explains (decoder-only,
with grouped key and value heads). Where a chapter is clearer with a different model, it says why.
