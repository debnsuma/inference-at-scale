"""Chapter 4, batching: figures, the slot animation, code panels, outputs and numbers."""

from __future__ import annotations

from bookkit import charts
from bookkit.figures import flow
from bookkit.svg import Fig

CH = "04-batching"
MB = 2**20


def ms(v: float) -> str:
    return f"{v:.0f}" if v >= 100 else f"{v:.1f}"


def secs(v: float) -> str:
    return f"{v:.1f}" if v >= 10 else f"{v:.2f}"


def times(v: float) -> str:
    return f"{v:.0f}" if v >= 10 else f"{v:.1f}"


# Figures


def rectangle(r: dict) -> Fig:
    """Four prompts padded on the left into one rectangle, three decode steps later."""
    lengths, written = r["lengths"], 3
    S, B, c = max(lengths), len(lengths), 26
    x0, y0 = 112, 64
    f = Fig(700, y0 + B * c + 108, "A batch is a rectangle: prompts padded on the left, with a mask")
    mx = x0 + (S + written) * c + 70  # where the mask is drawn
    f.text(x0, y0 - 14, "prompts, padded", "f-lbl small mute")
    f.text(x0 + S * c + 4, y0 - 14, "written", "f-lbl small mute")
    f.tag(mx, y0 - 28, "mask")
    for b, n in enumerate(lengths):
        y = y0 + b * c
        f.text(x0 - 12, y + 18, f"request {b}", "f-lbl small", "end")
        for s in range(S + written):
            real = s >= S - n
            cls = ("f-cell hot" if s == S + written - 1 else "f-cell cached" if s >= S
                   else "f-cell" if real else "f-cell waste")
            f.rect(x0 + s * c, y, c, c, cls)
            f.rect(mx + s * 21, y, 21, c, "f-cell" if real else "f-cell waste")
            f.text(mx + s * 21 + 10.5, y + 17.5, "1" if real else "0", "f-mono", "middle")
    for x, w in ((x0, (S + written) * c), (mx, (S + written) * 21)):  # coloured edges: B by S
        f.line(x, y0, x + w, y0, "f-edge eS")
        f.line(x, y0 + B * c, x + w, y0 + B * c, "f-edge eS")
        f.line(x, y0, x, y0 + B * c, "f-edge eB")
        f.line(x + w, y0, x + w, y0 + B * c, "f-edge eB")
        f.text(x + w / 2, y0 + B * c + 18, "S", "f-dim dS", "middle")
        f.text(x + w + 9, y0 + B * c / 2 + 5, "B", "f-dim dB")
    f.line(x0 + S * c, y0 - 8, x0 + S * c, y0 + B * c + 8, "f-axis")
    yl = y0 + B * c + 50
    f.swatch(x0 - 80, yl, "f-cell waste", "padding: hidden by the mask")
    f.swatch(x0 + 170, yl, "f-cell", "prompt token")
    f.swatch(x0 - 80, yl + 26, "f-cell cached", "written on an earlier step")
    f.swatch(x0 + 170, yl + 26, "f-cell hot", "written on this step: one column, every row")
    return f


def static_batch(r: dict) -> Fig:
    """One static batch on a time axis: how long each request wrote, and how long it then sat."""
    reqs, total = r["requests"], r["batch_s"]
    x0, w, y0, bh, gap = 96, 500, 44, 18, 7
    scale = w / (total * 1.12)
    f = Fig(700, y0 + (len(reqs) + 1) * (bh + gap) + 96, "One static batch: writing time and idle time")
    for i, q in enumerate(reqs):
        y = y0 + i * (bh + gap)
        f.text(x0 - 10, y + 14, f"request {q['rid']}", "f-lbl small", "end")
        f.rect(x0, y, q["done_s"] * scale, bh, "f-cell cached")
        if total - q["done_s"] > 0:
            f.rect(x0 + q["done_s"] * scale, y, (total - q["done_s"]) * scale, bh, "f-cell waste")
        f.text(x0 + total * scale + 10, y + 14, f"{q['max_new']} tokens", "f-tick")
    y = y0 + len(reqs) * (bh + gap)
    xa, xe = x0 + r["late_arrival_s"] * scale, x0 + total * scale
    f.text(x0 - 10, y + 14, "latecomer", "f-lbl small", "end")
    f.rect(xa, y, xe - xa, bh, "f-chip ghost")
    f.rect(xe, y, 9, bh, "f-cell hot")
    f.line(xe, y0 - 10, xe, y + bh + 6, "f-axis")
    f.text(xe, y0 - 16, f"the batch ends: {secs(total)} s", "f-tick strong", "middle")
    ya = y + bh + 14
    f.line(x0, ya, x0 + w, ya, "f-axis")
    step = 0.5 if total < 5 else 1 if total < 10 else 2
    k = 0
    while k * step <= total * 1.1:
        f.line(x0 + k * step * scale, ya - 4, x0 + k * step * scale, ya + 4, "f-axis")
        f.text(x0 + k * step * scale, ya + 18, f"{k * step:g}", "f-tick", "middle")
        k += 1
    f.text(x0 + w, ya + 36, "seconds since the batch started", "f-tick", "end")
    yl = ya + 58
    f.swatch(x0 - 80, yl, "f-cell cached", "writing its answer")
    f.swatch(x0 + 96, yl, "f-cell waste", "finished, still in the batch")
    f.swatch(x0 + 316, yl, "f-chip ghost", "waiting to get in")
    f.swatch(x0 + 470, yl, "f-cell hot", "first token")
    return f


def slots_frame(tr: dict, t: int) -> Fig:
    """Both schedules after t passes through the model. Everything not yet reached is blank."""
    names, slots, c = tr["names"], tr["slots"], 20
    width = max(tr["static"]["passes"], tr["continuous"]["passes"])
    x0, block = 92, slots * c + 78
    f = Fig(720, 34 + 2 * block + 92, "Slot timelines for static and continuous batching")
    for k, policy in enumerate(("static", "continuous")):
        rows = tr[policy]["rows"]
        y0 = 40 + k * block
        f.tag(x0, y0 - 28, f"{policy} batching")
        f.rect(x0, y0, width * c, slots * c, "f-chip ghost")  # the passes still to come
        for s, row in enumerate(rows):
            y = y0 + s * c
            f.text(x0 - 10, y + 15, f"slot {s}", "f-lbl small", "end")
            for i in range(width):
                ch = row[i] if i < min(t, len(row)) else " "
                now = i == t - 1
                cls = ("f-cell waste" if ch == "x" else "f-cell" if ch in ".-"
                       else "f-cell hot" if now else "f-cell cached")
                if ch == " ":
                    continue
                f.rect(x0 + i * c, y, c, c, cls)
                if ch in names or ch in "x-":
                    f.text(x0 + i * c + c / 2, y + 14.5, ch, "f-mono", "middle")
        # Who has arrived and is still waiting for a first token, and how many are finished.
        first = {n: min(row.index(n) for row in rows if n in row) for n in names}
        last = {n: max(row.rindex(n) for row in rows if n in row) for n in names}
        waiting = [n for n, q in zip(names, tr["scenario"], strict=True)
                   if q["arrival"] <= t - 1 and first[n] >= t]
        done = sum(last[n] < t for n in names)
        yq = y0 + slots * c + 8
        f.text(x0, yq + 14, "waiting:", "f-lbl small mute")
        for j, n in enumerate(waiting):
            f.rect(x0 + 62 + j * 24, yq, 20, 20, "f-chip")
            f.text(x0 + 72 + j * 24, yq + 14.5, n, "f-mono", "middle")
        f.text(x0 + width * c, yq + 14, f"finished: {done} of {len(names)}", "f-lbl small", "end")
    ya = 40 + 2 * block - 30
    f.line(x0, ya, x0 + width * c, ya, "f-axis")
    for i in range(0, width + 1, 4):
        f.line(x0 + i * c, ya - 4, x0 + i * c, ya + 4, "f-axis")
        f.text(x0 + i * c, ya + 18, str(i), "f-tick", "middle")
    f.text(x0 + width * c, ya + 36, "passes through the model", "f-tick", "end")
    yl = ya + 62
    f.swatch(x0 - 70, yl, "f-cell hot", "token written in this pass")
    f.swatch(x0 + 140, yl, "f-cell cached", "token written earlier")
    f.swatch(x0 + 316, yl, "f-cell waste", "x  finished, slot still held")
    f.swatch(x0 - 70, yl + 24, "f-cell", "-  paused while a newcomer's prompt is read")
    f.swatch(x0 + 316, yl + 24, "f-cell", "empty slot")
    return f


def slot_frames(tr: dict) -> list[tuple[Fig, str]]:
    s, c = tr["static"], tr["continuous"]
    frames = []
    for t in sorted({1, 4, 6, 9, 12, 16, c["passes"], s["passes"]}):
        if t == 1:
            cap = "Four requests are waiting. Both schedulers read their prompts in one pass."
        elif t <= 4:
            cap = ("D finishes. Continuous gives its slot to E at once. "
                   "Static keeps computing D's row and E waits.")
        elif t <= 6:
            cap = "B finishes and F takes its place. In the static batch two slots are now dead."
        elif t <= 9:
            cap = "Continuous has finished C and E too. Static computes four rows to write one token."
        elif t <= 12:
            cap = ("The static batch finally ends when A does. Only now can E, F, G and H start.")
        elif t <= 16:
            cap = "Continuous is down to its last request. Static is in its second batch."
        elif t == c["passes"]:
            cap = (f"Continuous is done after {c['passes']} passes with no dead slot. "
                   "Static is still on its last batch.")
        else:
            cap = (f"Static finishes after {s['passes']} passes, {s['dead']} slot-steps "
                   "of them spent on finished rows.")
        frames.append((slots_frame(tr, t), cap))
    return frames


def figures(result) -> dict:
    step = result("spark", CH, "01_step_vs_batch")["rows"]
    replay = result("spark", CH, "05_workload_replay")["rows"]
    size = result("spark", CH, "06_batch_size")["rows"]
    labels = [str(r["batch"]) for r in step]
    return {
        "c04_step_vs_batch": charts.line_chart(
            "Time of one decode step, and its cost per token, as the batch grows", labels,
            [("one decode step", [r["step_ms"] for r in step], "a"),
             ("cost per token", [r["per_token_ms"] for r in step], "b")],
            "milliseconds", "sequences in the batch", fmt="{:.1f}"),
        "c04_tokens_vs_batch": charts.bar_chart(
            "Tokens written per second as the batch grows", labels,
            [r["tokens_per_s"] for r in step], "tokens per second, all sequences",
            "sequences in the batch"),
        "c04_rectangle": rectangle(result("spark", CH, "02_padding_and_masks")),
        "c04_static_batch": static_batch(result("spark", CH, "03_static_waste")),
        "c04_static_flow": flow("Static batching", [
            ("Wait for a full batch", "or for the last request"),
            ("Prefill together", "padded to the longest prompt"),
            ("Decode together", "one token for every row"),
            ("Is every answer done?", "if not, all rows go round again")], loop=(3, 4)),
        "c04_continuous_flow": flow("Continuous batching", [
            ("Admit", "free slots take waiting requests"),
            ("Prefill the newcomers", "their prompts, in one pass"),
            ("Join", "their rows go under the batch"),
            ("Decode", "one token for everybody"),
            ("Leave", "finished rows are removed")], loop=(1, 5)),
        "c04_replay_throughput": charts.bar_chart(
            "Tokens per second for the same workload under four policies",
            [r["policy"] for r in replay], [r["tokens_per_s"] for r in replay],
            "tokens per second", "how the GPU is shared"),
        "c04_replay_ttft": charts.bar_chart(
            "Mean time to first token for the same workload under four policies",
            [r["policy"] for r in replay], [r["ttft_mean"] for r in replay],
            "seconds to first token, mean", "how the GPU is shared", fmt="{:.2f}"),
        "c04_price_tpot": charts.line_chart(
            "Time per output token as the batch limit grows", [str(r["limit"]) for r in size],
            [("99th percentile", [r["tpot_p99"] * 1000 for r in size], "a"),
             ("mean", [r["tpot_mean"] * 1000 for r in size], "b")],
            "ms between a user's tokens", "batch limit"),
        "c04_price_memory": charts.bar_chart(
            "Peak KV cache held as the batch limit grows", [str(r["limit"]) for r in size],
            [r["peak_cache_bytes"] / MB for r in size], "MB of KV cache at the peak",
            "batch limit"),
    }


def animations(result) -> dict:
    return {"c04_slots": slot_frames(result("spark", CH, "04_slot_timeline"))}


PANELS = {
    "c04_static": ("c04_static_flow", "code/04-batching/batching.py", "serve_static",
                   {1: ["clock.wait_until(waiting[0]", "close = clock.now()", "group = []",
                        "while (waiting", "and len(group)", "and waiting[0].arrival <= close",
                        "group.append", "full = len(group)", "if full or not waiting",
                        "close = group[-1]", "clock.wait_until(close)"],
                    2: ["batch = prefill(model, group)", 'clock.passed("prefill"'],
                    3: ["decode_step(model, batch)", 'clock.passed("decode"'],
                    4: ["while not all(r.done"]}, "code-wide"),
    "c04_continuous": ("c04_continuous_flow", "code/04-batching/batching.py", "serve_continuous",
                       {1: ["free = max_batch", "if batch:", "free -= len", "now = clock.now()",
                            "new = []", "while (waiting and len(new)",
                            "and waiting[0].arrival <= now", "new.append"],
                        2: ["fresh = prefill", 'clock.passed("prefill"'],
                        3: ["join(batch, fresh)"],
                        4: ["decode_step(model, batch)", 'clock.passed("decode"'],
                        5: ["if any(r.done", "keep_rows"]}, "code-wide"),
}

LISTINGS = {
    "c04_pad_left": ("code/04-batching/batching.py", "pad_left"),
    "c04_prefill": ("code/04-batching/batching.py", "prefill"),
    "c04_decode_step": ("code/04-batching/batching.py", "decode_step"),
    "c04_keep_rows": ("code/04-batching/batching.py", "keep_rows"),
    "c04_join": ("code/04-batching/batching.py", "join"),
}

OUTPUTS = {
    "c04_step": ("spark", CH, "01_step_vs_batch"),
    "c04_masks": ("spark", CH, "02_padding_and_masks", ("Four prompts", "a different computation")),
    "c04_waste": ("spark", CH, "03_static_waste"),
    "c04_timeline": ("spark", CH, "04_slot_timeline"),
    "c04_replay": ("spark", CH, "05_workload_replay"),
    "c04_size": ("spark", CH, "06_batch_size"),
}


def replay_numbers(r: dict) -> dict:
    out = {"requests": r["requests"], "rate": f"{r['rate']:g}", "batch": r["batch"],
           "wait_ms": f"{r['max_wait'] * 1000:.0f}",
           "span": f"{r['span_s']:.0f}", "tokens": f"{r['output_tokens']:,}"}
    for row, key in zip(r["rows"], ("one", "static", "dyn", "cont"), strict=True):
        out[key] = {"seconds": f"{row['seconds']:.1f}", "tps": f"{row['tokens_per_s']:.0f}",
                    "ttft": secs(row["ttft_mean"]), "ttft_p99": secs(row["ttft_p99"]),
                    "tpot": ms(row["tpot_mean"] * 1000), "tpot_p99": ms(row["tpot_p99"] * 1000),
                    "slot_use": f"{row['slot_use'] * 100:.0f}",
                    "after_last": f"{row['seconds'] - r['span_s']:.1f}"}
    one, static, dyn, cont = r["rows"]
    sizes = cont["batch_sizes"]
    out["cont_batch_mean"] = f"{sum(sizes) / len(sizes):.1f}"
    out["cont_batch_min"], out["cont_batch_max"] = min(sizes), max(sizes)
    out["dyn_first"] = dyn["batch_sizes"][0]
    out["cont_vs_one"] = times(cont["tokens_per_s"] / one["tokens_per_s"])
    out["cont_vs_static"] = times(cont["tokens_per_s"] / static["tokens_per_s"])
    out["static_vs_one"] = times(static["tokens_per_s"] / one["tokens_per_s"])
    out["tail_ratio"] = times(cont["tpot_p99"] / cont["tpot_mean"])
    return out


def variables(result) -> dict:
    step = result("spark", CH, "01_step_vs_batch")
    rows = {r["batch"]: r for r in step["rows"]}
    first, last = step["rows"][0], step["rows"][-1]
    a_rows = result("a100", CH, "01_step_vs_batch")["rows"]
    masks = result("spark", CH, "02_padding_and_masks")
    w = result("spark", CH, "03_static_waste")
    tl = result("spark", CH, "04_slot_timeline")
    size = result("spark", CH, "06_batch_size")
    lo, hi = size["rows"][0], size["rows"][-1]
    # Whether a batch of two was faster than a batch of one differs by machine, so the sentence
    # about it is chosen from the measurement.
    if rows[2]["step_ms"] < first["step_ms"] and step["layer_us_2"] < step["layer_us_1"]:
        pair = ("A step that carries two sequences was even a little quicker than a step that "
                "carries one. The last line of the output shows where that comes from: on "
                f"this GPU one large layer, timed on its own, takes {step['layer_us_1']:.0f} microseconds for one "
                f"row and {step['layer_us_2']:.0f} for two. Idle hardware is not even efficient "
                "at doing little.")
    elif rows[2]["step_ms"] < first["step_ms"]:
        pair = ("A step that carries two sequences was even a little quicker than a step that "
                "carries one, a sign of how far from full this GPU is with a single sequence.")
    else:
        pair = "A step that carries two sequences took hardly longer than a step that carries one."
    longest = max(w["requests"], key=lambda q: q["max_new"])
    same_real = sum(masks["real"]["masked_same"])
    if same_real == len(masks["lengths"]):
        mask_note = ("Here the gap was too small to change which token scored highest, so all "
                     "of the sequences wrote the same text. On a prompt where two tokens are "
                     "nearly tied it can tip the choice, and on other hardware the same script "
                     "does show a sequence taking the other branch.")
    else:
        mask_note = (f"Here it tipped a near tie: {same_real} of {len(masks['lengths'])} "
                     "sequences wrote the same text, and the output shows the other continuing "
                     "with a different, equally sensible phrase.")
    return {"c04": {
        "context": step["context"], "b_max": last["batch"],
        "step1": ms(first["step_ms"]), "step_max": ms(last["step_ms"]),
        "step8": ms(rows[8]["step_ms"]), "step32": ms(rows[32]["step_ms"]),
        "tps32": f"{rows[32]['tokens_per_s']:,.0f}",
        "knee_tps_pct": f"{(last['tokens_per_s'] / rows[32]['tokens_per_s'] - 1) * 100:.0f}",
        "knee_step_pct": f"{(last['step_ms'] / rows[32]['step_ms'] - 1) * 100:.0f}",
        "tps1": f"{first['tokens_per_s']:.0f}", "tps_max": f"{last['tokens_per_s']:,.0f}",
        "step_ratio": times(last["step_ms"] / first["step_ms"]),
        "tps_ratio": times(last["tokens_per_s"] / first["tokens_per_s"]),
        "per_token_max": f"{last['per_token_ms']:.1f}",
        "cache1_mb": f"{first['cache_bytes'] / MB:.0f}",
        "cache_max_mb": f"{last['cache_bytes'] / MB:,.0f}",
        "pair_note": pair,
        "a100": {"step1": ms(a_rows[0]["step_ms"]), "step_max": ms(a_rows[-1]["step_ms"]),
                 "tps_max": f"{a_rows[-1]['tokens_per_s']:,.0f}",
                 "tps_ratio": times(a_rows[-1]["tokens_per_s"] / a_rows[0]["tokens_per_s"])},
        "masks": {"changed_tiny": sum(not s for s in masks["tiny"]["unmasked_same"]),
                  "changed_real": sum(not s for s in masks["real"]["unmasked_same"]),
                  "n": len(masks["lengths"]), "new": masks["new"],
                  "gap": f"{masks['real']['gap_masked']:.1f}", "note": mask_note,
                  "same_real": same_real,
                  "gap_bad": f"{masks['real']['gap_unmasked']:.0f}"},
        "waste": {"batch": w["batch"], "width": w["width"],
                  "pad_pct": f"{w['pad_cells'] / w['cells'] * 100:.0f}",
                  "steps": w["decode_steps"], "longest": longest["max_new"],
                  "dead_pct": f"{w['dead_steps'] / w['slot_steps'] * 100:.0f}",
                  "batch_s": secs(w["batch_s"]), "idle_s": f"{w['idle_slot_s']:.1f}",
                  "slot_s": f"{w['batch'] * w['batch_s']:.1f}",
                  "cache_mb": f"{w['end_cache_bytes'] / MB:.0f}",
                  "pad_mb": f"{w['end_pad_bytes'] / MB:.0f}",
                  "dead_mb": f"{w['end_dead_bytes'] / MB:.0f}",
                  "useful_mb": f"{(w['end_cache_bytes'] - w['end_pad_bytes'] - w['end_dead_bytes']) / MB:.0f}",
                  "late_ms": f"{w['late_arrival_s'] * 1000:.0f}",
                  "late_wait": secs(w["late_wait_s"]),
                  "late_prefill_ms": f"{w['late_prefill_s'] * 1000:.0f}"},
        "tl": {"requests": len(tl["scenario"]), "slots": tl["slots"], "tokens": tl["tokens"],
               "static_passes": tl["static"]["passes"], "cont_passes": tl["continuous"]["passes"],
               "static_dead": tl["static"]["dead"], "cont_dead": tl["continuous"]["dead"],
               "cont_stalled": tl["continuous"]["stalled"],
               "static_wait": f"{tl['static']['mean_first_token']:.1f}",
               "cont_wait": f"{tl['continuous']['mean_first_token']:.1f}",
               "same": tl["continuous"]["same_as_alone"]},
        "replay": {"spark": replay_numbers(result("spark", CH, "05_workload_replay")),
                   "a100": replay_numbers(result("a100", CH, "05_workload_replay"))},
        "size": {"requests": size["requests"], "lo": lo["limit"], "hi": hi["limit"],
                 "tps_lo": f"{lo['tokens_per_s']:.0f}", "tps_hi": f"{hi['tokens_per_s']:.0f}",
                 "tps_ratio": times(hi["tokens_per_s"] / lo["tokens_per_s"]),
                 "tpot_lo": ms(lo["tpot_mean"] * 1000), "tpot_hi": ms(hi["tpot_mean"] * 1000),
                 "tpot_ratio": times(hi["tpot_mean"] / lo["tpot_mean"]),
                 "ttft_lo": secs(lo["ttft_mean"]), "ttft_hi": secs(hi["ttft_mean"]),
                 "cache_lo": f"{lo['peak_cache_bytes'] / MB:,.0f}",
                 "cache_hi": f"{hi['peak_cache_bytes'] / MB:,.0f}",
                 "pad_hi": f"{hi['peak_padding'] * 100:.0f}"},
    }}
