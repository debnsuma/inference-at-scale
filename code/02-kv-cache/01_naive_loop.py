"""Watch the autoregressive loop redo work it has already done.

Every step feeds the whole sequence through the model and keeps one row of the result.
Runs on a CPU in under a second: the model is tiny and its weights are random.
"""

import torch

from ias import save_result
from tiny_gpt import Config, TinyGPT

PROMPT_LEN, STEPS = 4, 8

torch.manual_seed(0)
model = TinyGPT(Config()).eval()
ids = torch.randint(0, model.cfg.vocab, (1, PROMPT_LEN))

print(f"{'step':>4} {'fed in':>7} {'used':>5} {'wasted':>7}   sequence")
rows = []
with torch.no_grad():
    for step in range(1, STEPS + 1):
        logits, _ = model(ids)  # (1, S, V): one row of logits per position
        fed = ids.shape[1]
        next_id = logits[:, -1].argmax(-1, keepdim=True)  # only the last row matters
        print(f"{step:>4} {fed:>7} {1:>5} {fed - 1:>7}   {ids[0].tolist()} -> {next_id.item()}")
        rows.append({"step": step, "positions_fed": fed, "rows_used": 1})
        ids = torch.cat([ids, next_id], dim=1)

total = sum(r["positions_fed"] for r in rows)
needed = PROMPT_LEN + STEPS - 1  # each position has to go through the model once
print(f"\nPositions pushed through the model: {total}. Positions that were new: {needed}.")
print(f"The loop did {total / needed:.1f}x the necessary work, and the ratio grows with length.")

save_result("02-kv-cache", "01_naive_loop",
            {"prompt_len": PROMPT_LEN, "steps": rows, "total": total, "needed": needed})
