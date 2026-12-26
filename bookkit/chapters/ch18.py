"""Chapter 18, an engine end to end: figures, the animation, code panels, outputs, numbers."""

from __future__ import annotations

from bookkit import charts
from bookkit.figures import flow
from bookkit.svg import Fig

CH = "18-an-engine-end-to-end"
CODE = f"code/{CH}"
KEYS = ["naive", "cache", "static", "continuous", "chunked", "paged"]  # the rungs, in order
SHORT = ["naive loop", "+ KV cache", "+ static batching", "+ continuous batching",
         "+ chunked prefill", "+ paged cache"]
NAMES = "ABCD"


def ms(v: float) -> str:
    return f"{v:,.0f}" if v >= 100 else f"{v:.1f}"


def times(a: float, b: float) -> str:
    """How many times larger a is than b, written so a small shift on a rerun stays true."""
    x = a / b
    return f"{x:.0f}" if x >= 10 else f"{x:.1f}"


# The request state machine

def states() -> Fig:
    f = Fig(724, 150, "The four states of a request")
    bw, gap, y = 146, 44, 24
    boxes = [("waiting", "in the queue"), ("prefill", "prompt being read"),
             ("decode", "one token a step"), ("done", "blocks returned")]
    moves = [("admitted:", "it gets its blocks"), ("prompt all in:", "its first token"),
             ("last token,", "or a stop token")]
    for i, (name, sub) in enumerate(boxes):
        x = 4 + i * (bw + gap)
        f.box(x, y, bw, 56, name, sub, big=True)
        if i < 3:
            f.wire([(x + bw, y + 28), (x + bw + gap - 1, y + 28)])
            cx = x + bw + gap / 2
            f.text(cx, y + 84, moves[i][0], "f-lbl small", "middle")
            f.text(cx, y + 102, moves[i][1], "f-lbl small mute", "middle")
    return f


# The model runner, as five numbered stages that match the comments in Engine.forward

def runner() -> Fig:
    stages = [("Gather", "the new tokens"), ("Look up", "their places"),
              ("Store", "new K and V"), ("Attend", "under the mask"),
              ("Score", "the next token")]
    bw, gap, y = 124, 24, 34
    f = Fig(4 + len(stages) * bw + (len(stages) - 1) * gap + 4, 104, "The model runner")
    for i, (title, sub) in enumerate(stages):
        x = 4 + i * (bw + gap)
        f.badge(x + bw / 2, y - 16, i + 1)
        f.box(x, y, bw, 56, title, sub, big=True)
        if i < len(stages) - 1:
            f.wire([(x + bw, y + 28), (x + bw + gap - 1, y + 28)])
    return f


# Token positions, block tables and places

def places() -> Fig:
    """A request that holds blocks 5 and 2 of a pool with blocks of 4 tokens."""
    block, blocks, table, tokens, hot = 4, 8, [5, 2], 7, 5
    cw, x0, y_top, y_pool = 18, 30, 54, 172
    f = Fig(x0 * 2 + blocks * block * cw + 3 * (blocks - 1), 262,
            "How a token position becomes a place in the block pool")

    def place_x(p):
        return x0 + p * cw + 3 * (p // block)

    f.tag(x0, 16, "the request's tokens")
    for t in range(tokens):
        f.rect(x0 + t * cw, y_top, cw, cw, "f-cell hot" if t == hot else "f-cell cached")
        f.text(x0 + t * cw + cw / 2, y_top + 13, t, "f-tick strong", "middle")
    f.text(x0 + tokens * cw + 16, y_top + 13, f"block table: {table}", "f-mono")
    f.text(x0 + tokens * cw + 16, y_top + 36,
           f"token {hot}: block table[{hot} // {block}] = {table[hot // block]}, "
           f"offset {hot} % {block} = {hot % block}", "f-lbl small")
    f.text(x0 + tokens * cw + 16, y_top + 56,
           f"place {table[hot // block]} * {block} + {hot % block} = "
           f"{table[hot // block] * block + hot % block}", "f-lbl small")
    where = {table[t // block] * block + t % block: t for t in range(tokens)}
    for p in range(blocks * block):
        cls = "f-cell" if p not in where else "f-cell hot" if where[p] == hot else "f-cell cached"
        f.rect(place_x(p), y_pool, cw, cw, cls)
        if p in where:
            f.text(place_x(p) + cw / 2, y_pool + 13, where[p], "f-tick strong", "middle")
    for b in range(blocks):
        f.rect(place_x(b * block), y_pool, block * cw, cw, "f-chip ghost" if b not in table
               else "f-shadow")
        f.text(place_x(b * block) + block * cw / 2, y_pool + 36, f"block {b}", "f-tick", "middle")
    # redraw the owned cells over the block outline, then the arrow for the marked token
    for p, t in where.items():
        f.rect(place_x(p), y_pool, cw, cw, "f-cell hot" if t == hot else "f-cell cached")
        f.text(place_x(p) + cw / 2, y_pool + 13, t, "f-tick strong", "middle")
    target = table[hot // block] * block + hot % block
    f.wire([(x0 + hot * cw + cw / 2, y_top + cw), (x0 + hot * cw + cw / 2, y_pool - 34),
            (place_x(target) + cw / 2, y_pool - 34), (place_x(target) + cw / 2, y_pool - 2)])
    f.tag(x0, y_pool + 52, "the pool: one strip of places per layer, cut into blocks")
    return f


# The animation: the engine one step at a time, from the run of 02_step_by_step.py

def step_frame(r: dict, i: int) -> Fig:
    """State after step i (0 = before the first step). Bars are to scale: one pixel per token."""
    plan, block = r["plan"], r["block"]
    frame = r["frames"][i - 1] if i else None
    f = Fig(720, 318, "The engine one step at a time")
    x0, y0, row, px = 104, 58, 50, 1.0
    f.text(x0, 24, "prompt, to scale: read so far", "f-lbl small mute")
    f.text(x0 + 306, 24, "answer", "f-lbl small mute")
    f.text(520, 24, f"pool: {r['blocks']} blocks of {block}", "f-lbl small mute")
    owner = {}
    for rid, (n, out) in enumerate(plan):
        y = y0 + rid * row
        req = frame["requests"][rid] if frame else {"state": "waiting", "cached": 0,
                                                     "written": 0, "blocks": []}
        read_now = dict(frame["prefill"]).get(rid, 0) if frame else 0
        wrote_now = frame is not None and (rid in frame["decode"]
                                           or (read_now and req["cached"] == n))
        f.tag(18, y + 3, NAMES[rid])
        f.text(46, y + 17, req["state"], "f-lbl small" if req["state"] != "done"
               else "f-lbl small mute")
        f.rect(x0, y, n * px, 24, "f-cell")
        f.rect(x0, y, (req["cached"] - read_now) * px, 24, "f-cell cached")
        if read_now:
            f.rect(x0 + (req["cached"] - read_now) * px, y, read_now * px, 24, "f-cell hot")
            f.text(x0 + (req["cached"] - read_now / 2) * px, y + 40, read_now, "f-tick strong",
                   "middle")
        f.rect(x0, y, n * px, 24, "f-chip ghost")
        for t in range(out):
            cls = "f-chip ghost" if t >= req["written"] else "f-cell hot" \
                if wrote_now and t == req["written"] - 1 else "f-cell cached"
            f.rect(x0 + 306 + t * 22, y + 3, 18, 18, cls)
        if req["state"] in ("prefill", "decode"):
            owner.update({b: NAMES[rid] for b in req["blocks"]})
    for b in range(r["blocks"]):
        x, y = 520 + (b % 5) * 38, y0 + (b // 5) * 44
        f.rect(x, y, 32, 36, "f-cell cached" if b in owner else "f-chip ghost")
        if b in owner:
            f.text(x + 16, y + 23, owner[b], "f-lbl head", "middle")
    f.text(520, y0 + 110, f"free: {r['blocks'] - len(owner)}", "f-lbl small")
    if frame:
        carried = len(frame["decode"]) + sum(n for _, n in frame["prefill"])
        f.text(520, y0 + 150, f"step {i}: {carried} tokens", "f-lbl head")
        f.text(520, y0 + 170, f"budget {r['budget']}", "f-lbl small mute")
    else:
        f.text(520, y0 + 150, "before the first step", "f-lbl head")
    yl = y0 + len(plan) * row + 34
    f.swatch(18, yl, "f-cell hot", "went through the model in this step")
    f.swatch(300, yl, "f-cell cached", "done earlier: in the cache, or already written")
    return f


def step_caption(r: dict, i: int) -> str:
    if i == 0:
        return "Four requests have arrived. Nothing is in the cache and all the blocks are free."
    fr = r["frames"][i - 1]
    parts = []
    if fr["decode"]:
        who = " and ".join(NAMES[x] for x in fr["decode"])
        parts.append(f"{who} each write a token" if len(fr["decode"]) > 1
                     else f"{who} writes a token")
    for rid, n in fr["prefill"]:
        done = fr["requests"][rid]["cached"] == r["plan"][rid][0]
        parts.append(f"{n} tokens of {NAMES[rid]}'s prompt are read"
                     + (", which completes it" if done else ""))
    finished = [NAMES[rid] for rid, q in enumerate(fr["requests"]) if q["state"] == "done"
                and (i == 1 or r["frames"][i - 2]["requests"][rid]["state"] != "done")]
    if finished:
        parts.append(" and ".join(finished) + (" finish" if len(finished) > 1 else " finishes")
                     + " and the blocks go back")
    return f"Step {i}: " + "; ".join(parts) + "."


# The ladder

def ladder(r: dict) -> Fig:
    """One row per rung: throughput as a bar, the numbers a user feels beside it."""
    rows = r["rungs"]
    top = max(s["tokens_per_s"] for s in rows)
    x0, bar, rh = 196, 230, 44
    f = Fig(720, 70 + len(rows) * rh, "The optimisation ladder")
    f.text(x0, 22, "throughput, tokens per second", "f-lbl small mute")
    f.text(x0 + bar + 76, 22, "TTFT p95", "f-lbl small mute")
    f.text(x0 + bar + 176, 22, "TPOT", "f-lbl small mute")
    f.text(x0 + bar + 246, 22, "good", "f-lbl small mute")
    for i, s in enumerate(rows):
        y = 36 + i * rh
        f.text(x0 - 12, y + 21, SHORT[i], "f-lbl", "end")
        w = bar * s["tokens_per_s"] / top
        f.rect(x0, y + 4, w, 26, "f-bar")
        f.text(x0 + w + 8, y + 22, f"{s['tokens_per_s']:.0f}", "f-tick strong")
        f.text(x0 + bar + 76, y + 22, seconds(s["ttft_p95_ms"]), "f-mono")
        f.text(x0 + bar + 176, y + 22, f"{ms(s['tpot_mean_ms'])} ms", "f-mono")
        f.text(x0 + bar + 246, y + 22, f"{100 * s['good_share']:.0f}%", "f-mono")
    f.text(x0, 54 + len(rows) * rh, f"the same {r['requests']} requests on every rung, "
           f"{r['rate']} arriving per second", "f-lbl small mute")
    return f


def seconds(v_ms: float) -> str:
    return f"{v_ms / 1000:.1f} s" if v_ms >= 1000 else f"{v_ms:.0f} ms"


def strip(r: dict) -> Fig:
    """Three seconds of two rungs, every step drawn as wide as it took."""
    window = 3.0
    shown = [(3, "continuous batching, prompts read whole"), (4, "the same, with a token budget")]
    worst = max(r["rungs"][3]["trace"], key=lambda t: t[1])
    t0 = max(0.0, worst[0] - 0.8)
    x0, w = 30, 660
    f = Fig(720, 250, "Steps of the engine with and without chunked prefill")
    for lane, (k, title) in enumerate(shown):
        y = 40 + lane * 86
        f.tag(x0, y - 26, title)
        for start, dur, _, prompt in r["rungs"][k]["trace"]:
            a, b = max(start, t0), min(start + dur / 1000, t0 + window)
            if b <= a:
                continue
            f.rect(x0 + (a - t0) / window * w, y, max((b - a) / window * w, 0.8), 34,
                   "f-cell hot" if prompt else "f-cell cached")
    axis = 208
    f.line(x0, axis, x0 + w, axis, "f-axis")
    for k in range(7):
        x = x0 + k * w / 6
        f.line(x, axis - 4, x, axis + 4, "f-axis")
        f.text(x, axis + 18, f"{t0 + k * window / 6:.1f}", "f-tick", "middle")
    f.text(x0 + w, axis + 36, "seconds since the first arrival", "f-tick", "end")
    f.swatch(x0, axis + 36, "f-cell hot", "a step that reads prompt tokens")
    f.swatch(x0 + 250, axis + 36, "f-cell cached", "a step of writers only")
    return f


FLOWS = {
    "c18_step": flow("One step of the engine", [
        ("Admit", "queue to running, if blocks are free"),
        ("Plan", "writers first, then prompt pieces"),
        ("Run the model", "K and V read and written in the pool"),
        ("Sample", "one token from each row of scores"),
        ("Stream and free", "token out; finished blocks back")], loop=(1, 5)),
}


def figures(result) -> dict:
    lad = result("spark", CH, "03_ladder")
    kn = result("spark", CH, "04_knobs")
    budget, cap, block = kn["token_budget"], kn["max_running"], kn["block"]
    labels = [b["value"].replace("inf", "no limit") for b in budget]
    return {
        "c18_states": states(),
        "c18_places": places(),
        "c18_runner": runner(),
        "c18_ladder": ladder(lad),
        "c18_strip": strip(lad),
        "c18_budget_pause": charts.bar_chart(
            "Token budget and the worst pause in any answer", labels,
            [b["worst_pause_ms"] for b in budget], "worst pause, ms",
            "token budget of one step"),
        "c18_budget_ttft": charts.bar_chart(
            "Token budget and the wait for a first token", labels,
            [b["ttft_p95_ms"] for b in budget], "TTFT p95, ms", "token budget of one step"),
        "c18_cap": charts.bar_chart(
            "Concurrency cap and the share of good requests", [c["value"] for c in cap],
            [100 * c["good_share"] for c in cap], "good requests, %",
            "most requests in progress at once (max_running)"),
        "c18_block": charts.bar_chart(
            "Block size and how many requests fit", [b["value"] for b in block],
            [b["peak_running"] for b in block], "most requests in one step",
            "tokens per cache block"),
    } | FLOWS


def animations(result) -> dict:
    r = result("spark", CH, "02_step_by_step")
    return {"c18_steps": [(step_frame(r, i), step_caption(r, i))
                          for i in range(len(r["frames"]) + 1)]}


PANELS = {
    "c18_step": ("c18_step", f"{CODE}/engine.py", "Engine.step",
                 {1: ["self.admit()"], 2: ["self.plan()"],
                  3: ["self.forward(writers, 1)", "self.forward([r], n)"],
                  4: ["sample("], 5: ["r.on_token", "self.free +=", "r.times.append"]},
                 "code-wide"),
}

LISTINGS = {
    "c18_request": (f"{CODE}/engine.py", "Request"),
    "c18_admit": (f"{CODE}/engine.py", "Engine.admit"),
    "c18_plan": (f"{CODE}/engine.py", "Engine.plan"),
    "c18_forward": (f"{CODE}/engine.py", "Engine.forward"),
    "c18_sample": (f"{CODE}/engine.py", "sample"),
    "c18_rungs": (f"{CODE}/03_ladder.py", ("# The same memory cut two ways",
                                           "each rung is the one above")),
}

OUTPUTS = {
    "c18_hello": ("spark", CH, "01_hello_engine", ("ms  user", "steps of the engine")),
    "c18_sbs": ("spark", CH, "02_step_by_step"),
    "c18_ladder": ("spark", CH, "03_ladder"),
    "c18_knobs": ("spark", CH, "04_knobs"),
    "c18_check": ("spark", CH, "05_library_check"),
}


def rung_vars(s: dict, requests: int) -> dict:
    return {"tps": f"{s['tokens_per_s']:.0f}", "seconds": f"{s['seconds']:.0f}",
            "ttft": seconds(s["ttft_mean_ms"]), "ttft_p95": seconds(s["ttft_p95_ms"]),
            "tpot": ms(s["tpot_mean_ms"]), "pause": seconds(s["worst_pause_ms"]),
            "good": f"{100 * s['good_share']:.0f}", "goodput": f"{s['goodput_per_s']:.1f}",
            "peak": s.get("peak_running", ""), "same": s.get("same_answers", ""),
            "steps": s.get("steps", "")}


def machine_vars(result, m: str) -> dict:
    lad = result(m, CH, "03_ladder")
    kn = result(m, CH, "04_knobs")
    hello = result(m, CH, "01_hello_engine")
    rungs = dict(zip(KEYS, lad["rungs"], strict=True))
    v = {"lad": {k: rung_vars(s, lad["requests"]) for k, s in rungs.items()}}
    naive, cache, top = rungs["naive"], rungs["cache"], rungs["paged"]
    v["lad"] |= {
        "requests": lad["requests"], "rate": lad["rate"], "long": lad["long_prompts"],
        "prompt_tokens": f"{lad['prompt_tokens']:,}", "output_tokens": f"{lad['output_tokens']:,}",
        "places": f"{lad['places']:,}", "max_len": f"{lad['max_len']:,}",
        "slots": lad["places"] // lad["max_len"],
        "cache_gb": f"{lad['places'] * 112 * 1024 / 2**30:.1f}",
        "slo_ttft_s": f"{lad['slo_ttft_ms'] / 1000:g}", "slo_tpot": lad["slo_tpot_ms"],
        "span_s": f"{lad['plan'][-1][0]:.0f}",
        "top_over_naive": times(top["tokens_per_s"], naive["tokens_per_s"]),
        "cache_over_naive": times(cache["tokens_per_s"], naive["tokens_per_s"]),
        "paged_over_chunked": times(top["tokens_per_s"], rungs["chunked"]["tokens_per_s"]),
    }
    v["hello"] = {"steps": hello["steps"], "tokens": sum(hello["tokens"]),
                  "ttft": [ms(t) for t in hello["ttft_ms"]]}
    v["knob"] = {name: {"v" + row["value"].replace("inf", "none"):
                        rung_vars(row, lad["requests"]) | {
                            "step_p95": ms(row["step_p95_ms"]),
                            "pool": f"{100 * row['pool_peak']:.0f}"}
                        for row in kn[name]}
                 for name in ("max_running", "token_budget", "block")}
    v["knob"]["rate"] = kn["rate"]
    best = max(kn["max_running"], key=lambda row: row["good_share"])
    caps = [row["value"] for row in kn["max_running"] if row["good_share"] == best["good_share"]]
    v["knob"]["best_cap"] = " and ".join(caps)
    v["knob"]["best_cap_word"] = "a cap of" if len(caps) == 1 else "caps of"
    v["knob"]["best_good"] = f"{100 * best['good_share']:.0f}"
    chk = result(m, CH, "05_library_check")
    v["check"] = {"requests": chk["requests"], "library": ms(chk["library_tpot_ms"]),
                  "engine": ms(chk["engine_tpot_ms"]), "same_alone": chk["same_alone"],
                  "same_together": chk["same_together"]}
    return v


def variables(result) -> dict:
    sbs = result("spark", CH, "02_step_by_step")
    return {"c18": {"spark": machine_vars(result, "spark"), "a100": machine_vars(result, "a100"),
                    "sbs": {"blocks": sbs["blocks"], "block": sbs["block"],
                            "budget": sbs["budget"], "steps": len(sbs["frames"])}}}
