"""Chapter 7, scheduling: figures, the animation, code panels, outputs and numbers."""

from __future__ import annotations

from bookkit import charts
from bookkit.svg import Fig

CH = "07-scheduling"
NAMES = {"prefill_first": "prefill first", "decode_first": "decode first",
         "chunked": "chunked prefill"}


def ms(v: float) -> str:
    return f"{v:,.0f}" if v >= 100 else f"{v:.1f}"


# The serving loop, drawn from the run of 01_serving_loop.py

def loop_grid(r: dict) -> Fig:
    """One column per pass, one row per cache slot: who read a prompt, who wrote a token."""
    table, slots = r["table"], r["slots"]
    cw, ch, x0, y0 = 50, 40, 78, 54
    f = Fig(x0 + len(table) * cw + 20, y0 + slots * (ch + 8) + 86,
            "What each cache slot did in each pass")
    f.text(x0, 20, "passes, one after another", "f-lbl small mute")
    f.wire([(x0 + 190, 16), (x0 + 250, 16)])
    for c in range(len(table)):
        f.text(x0 + c * cw + cw / 2, y0 - 10, c + 1, "f-tick", "middle")
    for s in range(slots):
        y = y0 + s * (ch + 8)
        f.text(x0 - 12, y + ch / 2 + 5, f"slot {s}", "f-lbl small", "end")
        for c, cells in enumerate(table):
            x, cell = x0 + c * cw, cells[s]
            if cell == "empty":
                f.rect(x + 3, y, cw - 6, ch, "f-chip ghost")
                continue
            who, what = cell.split(" ", 1)
            reads = what.startswith("reads")
            f.rect(x + 3, y, cw - 6, ch, "f-cell hot" if reads else "f-cell cached")
            f.text(x + cw / 2, y + (17 if reads else 25), who, "f-lbl head", "middle")
            if reads:
                f.text(x + cw / 2, y + 33, what.split()[1], "f-tick strong", "middle")
    yl = y0 + slots * (ch + 8) + 24
    f.swatch(x0, yl, "f-cell hot", "reads its whole prompt (prefill), and gets its first token")
    f.swatch(x0, yl + 24, "f-cell cached", "writes one more token (decode)")
    f.rect(x0, yl + 37, 14, 14, "f-chip ghost")
    f.text(x0 + 22, yl + 49, "slot empty", "f-lbl small")
    return f


def tall_flow(label: str, steps: list[tuple[str, str]], gap: int = 150) -> Fig:
    """The numbered steps of a loop, spaced out so the figure is about as tall as the code
    it stands beside. An arrow from the last step back to the first closes the loop."""
    bw, bh, x = 270, 56, 50
    f = Fig(410, 24 + len(steps) * (bh + gap) - gap + 16, label)
    centres = []
    for i, (title, sub) in enumerate(steps):
        y = 16 + i * (bh + gap)
        centres.append(y + bh / 2)
        with f.step(i + 1):
            f.box(x, y, bw, bh, title, sub, big=True)
            f.badge(x - 26, y + bh / 2, i + 1)
        if i < len(steps) - 1:
            f.wire([(x + bw / 2, y + bh), (x + bw / 2, y + bh + gap - 1)])
    a, b = centres[0], centres[-1]
    f.wire([(x + bw, b), (x + bw + 30, b), (x + bw + 30, a), (x + bw + 1, a)])
    f.text(x + bw + 38, (a + b) / 2 + 4, "repeat", "f-lbl")
    return f


# What goes into the next pass under each policy

def room() -> Fig:
    """Three users are writing and a 4,096-token prompt is waiting. What does the next pass hold?"""
    f = Fig(430, 392, "The next pass under each of the three policies")
    x0, sq, bh = 44, 24, 34
    rows = [(1, "prefill first", "room: unlimited"),
            (2, "decode first", "room: 0 while anyone writes"),
            (3, "chunked prefill", "room: budget - writers")]
    for n, title, sub in rows:
        y = 14 + (n - 1) * 116
        with f.step(n):
            f.badge(22, y + 12, n)
            f.text(x0, y + 17, title, "f-lbl head")
            f.text(x0 + 150, y + 17, sub, "f-lbl small mute")
            for i in range(3):  # one token for each of the three writers
                f.rect(x0 + i * (sq + 3), y + 32, sq, bh, "f-cell cached")
            px = x0 + 3 * (sq + 3) + 5
            if n == 1:
                f.rect(px, y + 32, 290, bh, "f-cell hot")
                f.text(px + 145, y + 54, "all 4,096 prompt tokens", "f-lbl small", "middle")
                note = "one very long pass: the writers wait for all of it"
            elif n == 2:
                f.rect(px + 20, y + 32, 270, bh, "f-chip ghost")
                f.text(px + 155, y + 54, "4,096 prompt tokens wait outside", "f-lbl small mute",
                       "middle")
                note = "a short pass: the newcomer waits for the writers"
            else:
                f.rect(px, y + 32, 46, bh, "f-cell hot")
                f.text(px + 23, y + 54, "509", "f-lbl small", "middle")
                f.rect(px + 66, y + 32, 224, bh, "f-chip ghost")
                f.text(px + 178, y + 54, "3,587 left for later passes", "f-lbl small mute",
                       "middle")
                note = "a slightly longer pass, with a budget of 512"
            f.text(x0, y + 86, note, "f-lbl small mute")
    f.swatch(x0, 376, "f-cell cached", "one token for a writer")
    f.swatch(x0 + 200, 376, "f-cell hot", "prompt tokens")
    return f


# The animation: the same arrivals under two policies, drawn to scale from the measured passes

def race(r: dict, cursor_ms: float | None) -> Fig:
    """Passes of 03_one_arrival.py on a common time axis. Only what has happened by `cursor_ms`
    is drawn, so a sequence of frames plays the two replays side by side."""
    runs = {k: r["runs"][k] for k in ("prefill_first", "chunked")}
    arrival, newcomer = r["plan"][3][0] * 1000, 3
    total = max(p["start"] * 1000 + p["ms"] for run in runs.values() for p in run["passes"])
    span = 100 * (int(total * 1.36 / 100) + 1)  # spare room on the right for the row labels
    x0, w, axis = 30, 660, 306
    scale = w / span
    f = Fig(720, 356, "The same arrivals under prefill first and under chunked prefill")
    now = span if cursor_ms is None else cursor_ms
    ax = x0 + arrival * scale
    f.line(ax, 20, ax, axis, "f-rule")
    f.text(ax + 6, 14, "the long prompt arrives", "f-tick strong")
    for lane, (key, run) in enumerate(runs.items()):
        y = 54 + lane * 140
        f.tag(x0 + w, y - 24, NAMES[key], "end")
        for p in run["passes"]:
            start, end = p["start"] * 1000, p["start"] * 1000 + p["ms"]
            if start >= now:
                continue
            carries = any(rid == newcomer for rid, _ in p["prefill"])
            f.rect(x0 + start * scale, y + 8, (min(end, now) - start) * scale, 36,
                   "f-bar" if carries else "f-box")
        for row, times, cls in ((60, run["user_times"], "a"), (82, run["new_times"], "b")):
            for t in times:
                if t * 1000 <= now:
                    f.o.append(f'<circle cx="{x0 + t * 1000 * scale:.1f}" cy="{y + row:g}" r="3.2" '
                               f'class="f-dot {cls}"/>')
        f.text(x0 + w, y + 64, "one user's tokens", "f-tick", "end")
        f.text(x0 + w, y + 86, "the newcomer's tokens", "f-tick", "end")
        first = run["new_times"][0] * 1000
        if now > arrival:  # the newcomer's wait so far, as a line from its arrival
            f.line(ax, y + 82, x0 + min(first, now) * scale - 5, y + 82, "f-axis")
        if first <= now:
            f.text(x0 + first * scale - 8, y + 100, f"first token: {first - arrival:.0f} ms",
                   "f-tick strong", "end")
    f.line(x0, axis, x0 + w, axis, "f-axis")
    for t in range(0, span + 1, 200):
        f.line(x0 + t * scale, axis - 4, x0 + t * scale, axis + 4, "f-axis")
        f.text(x0 + t * scale, axis + 18, f"{t}", "f-tick", "middle")
    f.text(x0 + w, axis + 40, "milliseconds", "f-tick", "end")
    f.swatch(x0, axis + 42, "f-bar", "a pass that carries part of the long prompt")
    f.swatch(x0 + 330, axis + 42, "f-box", "a pass of decode steps")
    if cursor_ms is not None and cursor_ms < span:
        cx = x0 + cursor_ms * scale
        f.line(cx, 24, cx, axis, "f-axis")
    return f


def race_frames(r: dict) -> list[tuple[Fig, str]]:
    pf, ck = r["runs"]["prefill_first"], r["runs"]["chunked"]
    arrival = r["plan"][3][0] * 1000
    n = r["plan"][3][1]
    big = max(pf["passes"], key=lambda p: p["ms"])
    big_end = big["start"] * 1000 + big["ms"]
    ck_first = ck["new_times"][0] * 1000
    mid = (big["start"] * 1000 + big_end) / 2
    steps = [
        (arrival, f"Until now the two replays are the same: three users get a token about every "
                  f"{pf['usual_gap_ms']:.0f} ms. Then a {n:,}-token prompt arrives."),
        (big["start"] * 1000 + 60, "Prefill first puts the whole prompt into the next pass. "
                                   f"Chunked prefill puts in a piece of {r['budget']} tokens at most."),
        (mid, "Above, one pass is still running and no user has had a token since it began. "
              "Below, tokens keep arriving, a little more slowly."),
        (big_end + 1, f"Above, the long pass ends after {big['ms']:.0f} ms. Everyone gets a token at "
                      "once: the users their next one, the newcomer its first."),
        (ck_first + 1, f"Below, the last piece goes in. The newcomer's first token arrives, and no "
                       f"user waited more than {ck['worst_gap_ms']:.0f} ms for a token."),
        (None, f"Both finish. The worst gap a user saw was {pf['worst_gap_ms']:.0f} ms above and "
               f"{ck['worst_gap_ms']:.0f} ms below."),
    ]
    # The two "first token" moments come in whichever order they were measured.
    steps = sorted(steps[:-1], key=lambda s: s[0]) + steps[-1:]
    return [(race(r, t), caption) for t, caption in steps]


# Measured comparisons

def policy_bars(r: dict) -> Fig:
    """Two bars per policy: what a newcomer waits for, and the worst silence a user sat through."""
    rows = r["policies"]
    top = charts.nice_max(max(max(v["ttft_mean_ms"], v["worst_stall_ms"]) for v in rows.values()))
    x0, w = 160, 420
    f = Fig(700, 40 + len(rows) * 84 + 44, "Time to first token and worst stall under each policy")
    for i, (key, v) in enumerate(rows.items()):
        y = 34 + i * 84
        f.text(x0 - 14, y + 30, NAMES[key], "f-lbl", "end")
        for j, (value, cls) in enumerate(((v["ttft_mean_ms"], "f-bar ink"),
                                          (v["worst_stall_ms"], "f-bar"))):
            f.rect(x0, y + j * 26, max(w * value / top, 2), 20, cls)
            f.text(x0 + max(w * value / top, 2) + 8, y + j * 26 + 15, f"{ms(value)} ms",
                   "f-tick strong")
    f.line(x0, 26, x0, 34 + len(rows) * 84 - 20, "f-axis")
    yl = 40 + len(rows) * 84 + 14
    f.swatch(x0, yl, "f-bar ink", "mean time to first token")
    f.swatch(x0 + 250, yl, "f-bar", "worst stall any user saw")
    return f


def load_chart(load: list) -> Fig:
    """TTFT against arrival rate. The series are named at their left ends, where the lines are
    far apart, because at the right end they climb through each other's labels."""
    p95, mean = [row["ttft_p95_ms"] for row in load], [row["ttft_mean_ms"] for row in load]
    f = charts.line_chart(
        "Time to first token as requests arrive faster", [f"{row['rate']:g}" for row in load],
        [("95th percentile", p95, "a"), ("mean", mean, "b")],
        "ms to first token", "requests arriving per second", end_labels=False)
    top = charts.nice_max(max(p95))
    for name, values in (("95th percentile", p95), ("mean", mean)):
        f.text(90, 264 - 230 * max(values[:2]) / top - 14, name, "f-tick strong")
    return f


def figures(result) -> dict:
    loop = result("spark", CH, "01_serving_loop")
    stall = result("spark", CH, "02_stall")
    one = result("spark", CH, "03_one_arrival")
    pol = result("spark", CH, "04_policies")
    chunk = result("spark", CH, "05_chunk_size")["rows"]
    load = result("spark", CH, "07_load")["rows"]
    return {
        "c07_loop": loop_grid(loop),
        "c07_stall": charts.bar_chart(
            "Time of one decode step when a prompt joins the pass",
            ["none"] + [f"{row['prompt_tokens']:,}" for row in stall["rows"]],
            [stall["decode_ms"]] + [row["pass_ms"] for row in stall["rows"]],
            "ms for the pass", "tokens in the prompt that joins the pass"),
        "c07_room": room(),
        "c07_serve": tall_flow("The scheduler's loop", [
            ("Let arrivals in", "requests whose time has come"),
            ("Plan the pass", "writers first, then prompt pieces"),
            ("Run the pass", "every token of it, together"),
            ("Hand out tokens", "each stamped with the time"),
            ("Let the finished leave", "their slot is free again")]),
        "c07_race_still": race(one, None),
        "c07_policies": policy_bars(pol),
        "c07_chunk_ttft": charts.bar_chart(
            "Time to first token of long prompts at each token budget",
            [f"{row['budget']:,}" for row in chunk], [row["ttft_long_ms"] for row in chunk],
            "ms to first token, long prompts", "token budget of one pass"),
        "c07_chunk_stall": charts.bar_chart(
            "Worst stall at each token budget",
            [f"{row['budget']:,}" for row in chunk], [row["worst_stall_ms"] for row in chunk],
            "ms, worst stall", "token budget of one pass"),
        "c07_load": load_chart(load),
    }


def animations(result) -> dict:
    return {"c07_race": race_frames(result("spark", CH, "03_one_arrival"))}


PANELS = {
    "c07_room": ("c07_room", "code/07-scheduling/scheduler.py", "prompt_room",
                 {1: ['"prefill_first"', "# everything"],
                  2: ['"decode_first"', "wait until nobody", "return 0 if decoding"],
                  3: ["chunked: the rest", "return max("]}, "even"),
    "c07_serve": ("c07_serve", "code/07-scheduling/scheduler.py",
                  ("while pending and", "free.sort(reverse=True)"),
                  {1: ["while pending and", "waiting.append"],
                   2: ["= plan(", "policy, budget, order, active", "work = ", "work.append"],
                   3: ["wait_for_gpu()", "clock = ", "run_pass", "picked = ", "ms = (", "start, now"],
                   4: ["r.fed += n", "r.last =", "r.tokens.append", "r.times.append"],
                   5: ["r.max_new", "active.remove", "engine.release(r.slot)", "free.append", "free.sort"]},
                  "code-wide"),
}

LISTINGS = {
    "c07_plan": ("code/07-scheduling/scheduler.py", "plan"),
}

OUTPUTS = {
    "c07_loop": ("spark", CH, "01_serving_loop"),
    "c07_stall": ("spark", CH, "02_stall"),
    "c07_one": ("spark", CH, "03_one_arrival"),
    "c07_policies": ("spark", CH, "04_policies"),
    "c07_chunk": ("spark", CH, "05_chunk_size"),
    "c07_order": ("spark", CH, "06_queue_order"),
    "c07_load": ("spark", CH, "07_load"),
}


def variables(result) -> dict:
    v: dict = {}
    for m in ("spark", "a100"):
        stall = result(m, CH, "02_stall")
        one = result(m, CH, "03_one_arrival")
        pol = result(m, CH, "04_policies")
        chunk = result(m, CH, "05_chunk_size")["rows"]
        order = result(m, CH, "06_queue_order")
        load = result(m, CH, "07_load")["rows"]
        loop = result(m, CH, "01_serving_loop")
        v[m] = {
            "loop": {"same": loop["same_answers"], "requests": len(loop["plan"]),
                     "passes": len(loop["table"]), "slots": loop["slots"]},
            "stall": {"decode": ms(stall["decode_ms"]), "running": stall["running"],
                      **{f"p{row['prompt_tokens']}": {
                          "ms": ms(row["pass_ms"]), "x": f"{row['slowdown']:.0f}",
                          "alone": ms(row["alone_ms"])} for row in stall["rows"]}},
            "one": {"budget": one["budget"], "prompt": f"{one['plan'][3][1]:,}",
                    "arrival": f"{one['plan'][3][0] * 1000:.0f}",
                    **{k: {"ttft": ms(run["ttft_ms"]), "usual": ms(run["usual_gap_ms"]),
                           "worst": ms(run["worst_gap_ms"]), "passes": run["prompt_passes"],
                           "prompt_ms": ms(run["prompt_ms"]),
                           "ratio": f"{run['worst_gap_ms'] / run['usual_gap_ms']:.0f}"}
                       for k, run in one["runs"].items()}},
            "pol": {"requests": pol["requests"], "rate": f"{pol['rate']:g}",
                    "long": pol["long_prompts"], "same": pol["same_answers"],
                    "budget": pol["budget"],
                    **{k: {"ttft": ms(s["ttft_mean_ms"]), "p95": ms(s["ttft_p95_ms"]),
                           "tpot": ms(s["tpot_mean_ms"]), "p99": ms(s["gap_p99_ms"]),
                           "stall": ms(s["worst_stall_ms"]), "tps": f"{s['tokens_per_s']:.0f}",
                           "backlog_tps": f"{pol['backlog'][k]['tokens_per_s']:.0f}",
                           "backlog_s": f"{pol['backlog'][k]['seconds']:.1f}"}
                       for k, s in pol["policies"].items()}},
            "chunk": {f"b{row['budget']}": {
                "ttft": ms(row["ttft_mean_ms"]), "long": ms(row["ttft_long_ms"]),
                "short": ms(row["ttft_short_ms"]), "tpot": ms(row["tpot_mean_ms"]),
                "stall": ms(row["worst_stall_ms"]), "tps": f"{row['tokens_per_s']:.0f}",
                "alone": ms(row["alone_ms"])}
                for row in chunk},
            "order": {"rate": f"{order['rate']:g}", "long": order["long_prompts"],
                      "requests": order["requests"],
                      **{k: {"ttft": ms(s["ttft_mean_ms"]), "p95": ms(s["ttft_p95_ms"]),
                             "short": ms(s["short_mean_ms"]), "short_max": ms(s["short_max_ms"]),
                             "long": ms(s["long_mean_ms"]), "long_max": ms(s["long_max_ms"])}
                         for k, s in order["orders"].items()}},
            "load": {f"r{row['rate']:g}": {
                "ttft": ms(row["ttft_mean_ms"]), "p95": ms(row["ttft_p95_ms"]),
                "tpot": ms(row["tpot_mean_ms"]), "drain": f"{row['drain_s']:.1f}",
                "occupancy": f"{row['sequences_per_pass']:.1f}"} for row in load},
        }
    return {"c07": v}
