"""Generate an answer one token at a time and time every token.

Two numbers describe what the user feels:
    time to first token (TTFT): the wait before anything appears
    time per output token (TPOT): the rhythm of the text after that
"""

import torch

from ias import DEFAULT_MODEL, load_model, save_result, timer

QUESTION = "In two sentences, why is the sky blue?"
MAX_NEW_TOKENS = 64

tok, model = load_model()
kwargs = {"enable_thinking": False} if "qwen3" in DEFAULT_MODEL.lower() else {}
text = tok.apply_chat_template([{"role": "user", "content": QUESTION}],
                               tokenize=False, add_generation_prompt=True, **kwargs)
ids = tok(text, return_tensors="pt").input_ids.to(model.device)

with torch.no_grad():  # warm up so one-time setup is not counted as latency
    model(ids[:, :4])

print(f"model:  {DEFAULT_MODEL}")
print(f"prompt: {QUESTION}  ({ids.shape[1]} tokens)\nanswer: ", end="", flush=True)

times, pieces = [], []
with torch.no_grad():
    # Prefill: the whole prompt goes through the model in one pass.
    with timer() as t:
        out = model(ids, use_cache=True)
    for _ in range(MAX_NEW_TOKENS):
        times.append(t.ms)
        next_id = out.logits[:, -1].argmax(-1, keepdim=True)  # greedy: take the likeliest
        if next_id.item() == tok.eos_token_id:
            break
        piece = tok.decode(next_id[0])
        pieces.append(piece)
        print(piece, end="", flush=True)
        # Decode: one new token in, the rest comes from the cache.
        with timer() as t:
            out = model(next_id, cache=out.cache, use_cache=True)

ttft, rest = times[0], times[1:]
tpot = sum(rest) / len(rest)
print(f"\n\ntime to first token:   {ttft:7.1f} ms   (prefill of {ids.shape[1]} tokens)")
print(f"time per output token: {tpot:7.1f} ms   ({1000 / tpot:.0f} tokens per second)")
print(f"whole answer:          {sum(times):7.1f} ms   for {len(pieces)} tokens")

save_result("01-introduction", "01_first_generation", {
    "model": DEFAULT_MODEL, "question": QUESTION,
    "prompt_tokens": ids.shape[1], "output_tokens": len(pieces),
    "ttft_ms": ttft, "tpot_ms": tpot, "token_ms": times, "answer": "".join(pieces),
})
