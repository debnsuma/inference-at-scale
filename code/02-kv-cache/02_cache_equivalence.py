"""Does a KV cache change the answer? Generate the same text both ways and compare.

The cache stores results, it does not approximate them, so the tokens must be identical
and the logits equal up to floating-point rounding.
"""

import torch

from ias import save_result
from tiny_gpt import Config, TinyGPT, cache_bytes, formula_bytes, generate_cached, generate_naive

PROMPT_LEN, STEPS = 8, 48

torch.manual_seed(0)
cfg = Config()
model = TinyGPT(cfg).eval()
prompt = torch.randint(0, cfg.vocab, (1, PROMPT_LEN))

model.positions_processed = 0
naive_ids, naive_logits = generate_naive(model, prompt, STEPS)
naive_work = model.positions_processed

model.positions_processed = 0
cached_ids, cached_logits = generate_cached(model, prompt, STEPS)
cached_work = model.positions_processed

same_tokens = torch.equal(naive_ids, cached_ids)
max_diff = (naive_logits - cached_logits).abs().max().item()
print(f"same tokens:        {same_tokens}")
print(f"largest logit gap:  {max_diff:.2e}")
print(f"positions computed: {naive_work} without a cache, {cached_work} with one "
      f"({naive_work / cached_work:.1f}x less work)")

# What the cache costs: K and V for every layer, head and position.
_, cache = model(prompt)
measured = cache_bytes(cache)
predicted = formula_bytes(cfg.layers, cfg.heads, cfg.width // cfg.heads, PROMPT_LEN, 4)
print(f"cache after the prompt: {measured} bytes measured, {predicted} bytes from the formula")

assert same_tokens and max_diff < 1e-4 and measured == predicted
save_result("02-kv-cache", "02_cache_equivalence", {
    "same_tokens": same_tokens, "max_logit_gap": max_diff,
    "positions_naive": naive_work, "positions_cached": cached_work,
    "cache_bytes_measured": measured, "cache_bytes_formula": predicted,
})
