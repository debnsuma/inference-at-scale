"""Time each generated token of a real model, with and without the KV cache.

Without the cache every step reprocesses the whole context, so a token costs more the
longer the context is. With it, a step processes one position.

    uv run python code/02-kv-cache/03_latency_benchmark.py
    IAS_MODEL=Qwen/Qwen3-4B uv run python code/02-kv-cache/03_latency_benchmark.py
"""

import argparse

import torch

from ias import DEFAULT_MODEL, filler_ids, load_model, save_result, timer

parser = argparse.ArgumentParser()
parser.add_argument("--contexts", type=int, nargs="+", default=[256, 1024, 2048, 4096, 8192])
parser.add_argument("--steps", type=int, default=32)
args = parser.parse_args()

tok, model = load_model()
print(f"model: {DEFAULT_MODEL}")


@torch.no_grad()
def decode_without_cache(ids, steps):
    times, tokens = [], []
    for _ in range(steps):
        with timer() as t:
            out = model(ids, use_cache=False)  # all S positions again
        nxt = out.logits[:, -1].argmax(-1, keepdim=True)
        ids = torch.cat([ids, nxt], dim=1)
        times.append(t.ms)
        tokens.append(nxt.item())
    return times, tokens


@torch.no_grad()
def decode_with_cache(ids, steps):
    with timer() as t:
        out = model(ids, use_cache=True)  # the prompt, once
    prefill_ms = t.ms
    past = out.cache
    nxt = out.logits[:, -1].argmax(-1, keepdim=True)
    times, tokens = [], [nxt.item()]
    for _ in range(steps - 1):
        with timer() as t:
            out = model(nxt, cache=past, use_cache=True)  # 1 position
        past = out.cache
        nxt = out.logits[:, -1].argmax(-1, keepdim=True)
        times.append(t.ms)
        tokens.append(nxt.item())
    return prefill_ms, times, tokens


with torch.no_grad():  # warm up: the first calls pay one-time setup costs
    warm = filler_ids(tok, 64)
    decode_without_cache(warm, 2)
    decode_with_cache(warm, 3)

rows = []
print(f"\n{'context':>8} {'no cache':>12} {'with cache':>12} {'speedup':>9} "
      f"{'prefill':>10} {'same text':>10}")
for context in args.contexts:
    ids = filler_ids(tok, context)
    no_cache, tokens_a = decode_without_cache(ids, args.steps)
    prefill_ms, cached, tokens_b = decode_with_cache(ids, args.steps)
    a, b = sum(no_cache) / len(no_cache), sum(cached) / len(cached)
    agree = sum(x == y for x, y in zip(tokens_a, tokens_b, strict=True)) / args.steps
    print(f"{context:>8} {a:>9.1f} ms {b:>9.1f} ms {a / b:>8.1f}x "
          f"{prefill_ms:>7.1f} ms {agree:>9.0%}")
    rows.append({"context": context, "no_cache_ms": no_cache, "cache_ms": cached,
                 "no_cache_mean_ms": a, "cache_mean_ms": b, "speedup": a / b,
                 "prefill_ms": prefill_ms, "token_agreement": agree})

print("\nPer-token time. Without the cache it climbs with the context. With it, it stays flat.")
save_result("02-kv-cache", "03_latency_benchmark",
            {"model": DEFAULT_MODEL, "steps": args.steps, "rows": rows})
