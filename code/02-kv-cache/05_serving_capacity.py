"""How many conversations fit on this machine at once?

Weights are a fixed cost. The KV cache is paid again for every concurrent sequence,
so it, not the weights, decides how many users one GPU can hold.
"""

from ias import DEFAULT_MODEL, gpu_name, load_model, save_result, total_memory_bytes
from tiny_gpt import formula_bytes

RESERVE = 0.10  # keep a tenth of memory free for activations and the runtime

tok, model = load_model()
cfg = model.config
d = getattr(cfg, "head_dim", None) or cfg.hidden_size // cfg.num_attention_heads
weights = model.get_memory_footprint()
total = total_memory_bytes()
budget = total * (1 - RESERVE) - weights

GB = 2**30
print(f"machine: {gpu_name()}   memory {total / GB:.0f} GB")
print(f"model:   {DEFAULT_MODEL}   weights {weights / GB:.2f} GB")
print(f"left for KV cache after a {RESERVE:.0%} reserve: {budget / GB:.1f} GB\n")

rows = []
print(f"{'context':>8} {'cache per user':>15} {'users that fit':>15}")
for S in [1024, 4096, 16384, 32768]:
    per_user = formula_bytes(cfg.num_hidden_layers, cfg.num_key_value_heads, d, S, 2)
    users = int(budget // per_user)
    print(f"{S:>8} {per_user / 2**20:>12.0f} MB {users:>15}")
    rows.append({"context": S, "bytes_per_user": per_user, "users": users})

print("\nFour times the context means a quarter of the users.")
save_result("02-kv-cache", "05_serving_capacity",
            {"model": DEFAULT_MODEL, "weights_bytes": weights, "total_bytes": total,
             "reserve": RESERVE, "rows": rows})
