"""What the KV cache costs in memory: the formula, checked against the real tensors.

    bytes = 2 x L x H_kv x d x S x bytes_per_value        (per sequence)

2 is for K and V, L layers, H_kv key/value heads, d head width, S tokens so far.
"""

import torch

from ias import DEFAULT_MODEL, cache_layers, filler_ids, load_model, save_result
from tiny_gpt import formula_bytes

tok, model = load_model()
cfg = model.config
L, H_kv = cfg.num_hidden_layers, cfg.num_key_value_heads
d = getattr(cfg, "head_dim", None) or cfg.hidden_size // cfg.num_attention_heads
print(f"model: {DEFAULT_MODEL}   L={L}  H={cfg.num_attention_heads}  H_kv={H_kv}  d={d}")

rows = []
print(f"\n{'tokens S':>9} {'measured':>12} {'formula':>12}   shape of one layer's K")
for S in [256, 1024, 4096, 8192]:
    with torch.no_grad():
        past = model(filler_ids(tok, S), use_cache=True).cache
    layers = cache_layers(past)
    K = layers[0][0]  # (B, H_kv, S, d)
    measured = sum(t.nelement() * t.element_size() for pair in layers for t in pair)
    predicted = formula_bytes(L, H_kv, d, S, K.element_size())
    assert measured == predicted, (measured, predicted)
    print(f"{S:>9} {measured / 2**20:>9.1f} MB {predicted / 2**20:>9.1f} MB   {tuple(K.shape)}")
    rows.append({"tokens": S, "measured_bytes": measured, "formula_bytes": predicted,
                 "k_shape": list(K.shape)})
    del past, layers, K

per_token = formula_bytes(L, H_kv, d, 1, 2)
print(f"\nEvery new token adds {per_token / 1024:.0f} KB to the cache of one sequence.")

# The same formula for other models, from their published configurations.
MODELS = {
    "GPT-2 small": {"layers": 12, "kv_heads": 12, "head_dim": 64, "context": 1024},
    "Qwen3-1.7B": {"layers": 28, "kv_heads": 8, "head_dim": 128, "context": 32768},
    "Qwen3-4B": {"layers": 36, "kv_heads": 8, "head_dim": 128, "context": 32768},
    "Llama 3.1 8B": {"layers": 32, "kv_heads": 8, "head_dim": 128, "context": 131072},
    "Llama 3.3 70B": {"layers": 80, "kv_heads": 8, "head_dim": 128, "context": 131072},
}
table = []
print(f"\n{'model':<16} {'per token':>10} {'8K context':>11} {'full context':>13}")
for name, m in MODELS.items():
    one = formula_bytes(m["layers"], m["kv_heads"], m["head_dim"], 1, 2)  # bytes per token
    full = one * m["context"]
    print(f"{name:<16} {one / 1024:>7.0f} KB {one * min(8192, m['context']) / 2**30:>8.2f} GB "
          f"{full / 2**30:>10.2f} GB")
    table.append({"model": name, **m, "bytes_per_token": one, "bytes_full_context": full})

save_result("02-kv-cache", "04_cache_memory",
            {"model": DEFAULT_MODEL, "layers": L, "kv_heads": H_kv, "head_dim": d,
             "bytes_per_token": per_token, "rows": rows, "models": table})
