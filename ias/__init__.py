"""Shared helpers for the Inference at Scale code samples.

Everything a script needs that is not the idea being taught lives here:
picking the device, timing GPU work correctly, loading the model, and
writing a result file the book can read.
"""

from __future__ import annotations

import json
import os
import platform
import re
import time
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"

# One small, recent, openly licensed decoder-only model for every chapter that
# needs real weights. Override with IAS_MODEL=Qwen/Qwen3-4B (or any causal LM).
DEFAULT_MODEL = os.environ.get("IAS_MODEL", "Qwen/Qwen3-1.7B")

FILLER = (
    "Inference is the part of machine learning that users actually touch. "
    "A model is trained once, but it answers requests millions of times, "
    "and every one of those answers is produced one token at a time. "
)


def device() -> torch.device:
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def gpu_name() -> str:
    if torch.cuda.is_available():
        return torch.cuda.get_device_name(0)
    return "Apple GPU (MPS)" if device().type == "mps" else "CPU"


def total_memory_bytes() -> int:
    """Memory the accelerator can use. On unified-memory machines this is system RAM."""
    if torch.cuda.is_available():
        return torch.cuda.mem_get_info(0)[1]
    return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")


def machine_tag() -> str:
    """Short folder name for this machine's results, for example nvidia-gb10."""
    tag = os.environ.get("IAS_MACHINE") or gpu_name()
    return re.sub(r"[^a-z0-9]+", "-", tag.lower()).strip("-")


def sync() -> None:
    """GPU calls return before the work finishes. Wait for it before reading a clock."""
    if torch.cuda.is_available():
        torch.cuda.synchronize()
    elif device().type == "mps":
        torch.mps.synchronize()


class timer:
    """Time a block in milliseconds, counting only GPU work that has finished.

        with timer() as t:
            out = model(ids)
        print(t.ms)
    """

    def __enter__(self):
        sync()
        self.start = time.perf_counter()
        return self

    def __exit__(self, *exc):
        sync()
        self.ms = (time.perf_counter() - self.start) * 1000.0


def environment() -> dict:
    import transformers

    return {
        "gpu": gpu_name(),
        "gpu_count": torch.cuda.device_count(),
        "memory_gb": round(total_memory_bytes() / 1024**3, 1),
        "arch": platform.machine(),
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "python": platform.python_version(),
    }


def save_result(chapter: str, name: str, payload: dict) -> Path:
    """Write results/<machine>/<chapter>/<name>.json. The book reads numbers from here."""
    path = RESULTS / machine_tag() / chapter / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"env": environment(), **payload}, indent=2) + "\n")
    return path


def load_model(name: str = DEFAULT_MODEL):
    """Return (tokenizer, model) on the best device, in half precision on a GPU."""
    from transformers import AutoModelForCausalLM, AutoTokenizer

    dev = device()
    dtype = torch.bfloat16 if dev.type == "cuda" else torch.float32
    tok = AutoTokenizer.from_pretrained(name)
    model = AutoModelForCausalLM.from_pretrained(name, dtype=dtype).to(dev).eval()
    return tok, model


def filler_ids(tok, n: int) -> torch.Tensor:
    """Exactly n token ids of plain English, shape (1, n). No dataset download needed."""
    ids = tok(FILLER, return_tensors="pt").input_ids[0]
    reps = n // len(ids) + 1
    return ids.repeat(reps)[:n].unsqueeze(0).to(device())


def cache_layers(cache) -> list[tuple[torch.Tensor, torch.Tensor]]:
    """The (K, V) tensor pair of every layer of a transformers cache object."""
    return [(layer.keys, layer.values) for layer in cache.layers]
