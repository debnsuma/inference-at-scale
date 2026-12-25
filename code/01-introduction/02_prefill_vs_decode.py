"""Prefill and decode are two different workloads. Measure both as the prompt grows.

Prefill handles the whole prompt in one parallel pass. Decode then produces one token per
pass. A longer prompt makes prefill slower, while a decode step barely notices.
"""

import torch

from ias import DEFAULT_MODEL, filler_ids, load_model, save_result, timer

PROMPTS = [128, 512, 2048, 8192]
DECODE_STEPS = 16

tok, model = load_model()
with torch.no_grad():
    model(filler_ids(tok, 32))  # warm up

rows = []
print(f"model: {DEFAULT_MODEL}\n")
print(f"{'prompt':>7} {'prefill':>11} {'prefill rate':>15} {'decode step':>13} {'decode rate':>14}")
with torch.no_grad():
    for S in PROMPTS:
        ids = filler_ids(tok, S)
        with timer() as t:
            out = model(ids, use_cache=True)
        prefill = t.ms
        steps = []
        for _ in range(DECODE_STEPS):
            nxt = out.logits[:, -1].argmax(-1, keepdim=True)
            with timer() as t:
                out = model(nxt, cache=out.cache, use_cache=True)
            steps.append(t.ms)
        decode = sum(steps) / len(steps)
        print(f"{S:>7} {prefill:>8.1f} ms {S / prefill * 1000:>9.0f} tok/s "
              f"{decode:>10.1f} ms {1000 / decode:>8.0f} tok/s")
        rows.append({"prompt_tokens": S, "prefill_ms": prefill, "decode_ms": decode,
                     "decode_step_ms": steps})

print("\nPrefill reads thousands of tokens per second. Decode writes tens. Same model, same GPU.")
save_result("01-introduction", "02_prefill_vs_decode", {"model": DEFAULT_MODEL, "rows": rows})
