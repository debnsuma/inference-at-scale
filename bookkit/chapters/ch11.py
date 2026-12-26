"""Chapter 11, splitting prefill from decode: figures, the animation, code panels and numbers."""

from __future__ import annotations

import math

from bookkit import charts
from bookkit.figures import flow
from bookkit.svg import ROW, Fig

CH = "11-prefill-decode-split"
WAYS = {"shared, whole prompts": "whole", "shared, chunked": "chunked", "split": "split"}
MIXES = {"long prompts, short answers": "prompts", "short prompts, long answers": "answers"}
GB = 2**30


def ms(v: float) -> str:
    return f"{v:,.0f}" if v >= 100 else f"{v:.1f}"


def mb(b: float) -> str:
    return f"{b / 2**20:,.0f}"


# The handoff, drawn to scale: K and V are S rows tall and d wide, one copy per head

KW = 96  # drawn width of d, as everywhere in the book


def kv(f: Fig, cx: float, y: float, name: str, rows: int, state: str, new: int = 0):
    """One of K or V with its top-left at (cx - KW / 2, y). state is 'ghost' (not here),
    'held' (stored on this GPU) or 'moving' (crossing the link). The last `new` rows are
    marigold: written by the pass that just ran."""
    x, h = cx - KW / 2, rows * ROW
    if state == "ghost":
        f.rect(x, y, KW, 7 * ROW, "f-chip ghost")
        f.tag(x - 8, y, name, "end")
        return
    for k in (2, 1):  # one copy per head
        f.rect(x + 5 * k, y - 5 * k, KW, h, "f-shadow")
    for r in range(rows):
        hot = state == "moving" or r >= rows - new
        f.rect(x, y + r * ROW, KW, ROW, "f-cell hot" if hot else "f-cell cached")
    for x1, y1, x2, y2, dim in ((x, y, x + KW, y, "d"), (x, y + h, x + KW, y + h, "d"),
                                (x, y, x, y + h, "S"), (x + KW, y, x + KW, y + h, "S")):
        f.line(x1, y1, x2, y2, f"f-edge e{dim}")
    f.text(x - 9, y + h / 2 + 22, "S", "f-dim dS", "end")
    f.text(cx, y + h + 16, "d", "f-dim dd", "middle")
    f.tag(x - 8, y, name, "end")


def handoff(step: int) -> Fig:
    """One request crossing from the prefill GPU to the decode GPU. Everything that does not
    move is drawn at the same place in every frame."""
    f = Fig(740, 484, "A prompt is prefilled on one GPU and its cache is copied to another")
    G0, LINK, G1 = 150, 370, 590  # centres of the three columns
    top, ky, vy, bottom, ay = 44, 132, 284, 420, 448
    for cx, title, sub in ((G0, "GPU 0", "reads prompts"), (G1, "GPU 1", "writes answers")):
        f.rect(cx - 130, top, 260, bottom - top, "f-panel")
        f.tag(cx - 130, top - 22, f"{title}: {sub}")
    f.text(LINK, top + 2, "the link", "f-lbl small mute", "middle")
    for y in (ky + 42, vy + 42):
        f.wire([(G0 + 130, y), (G1 - 130, y)], arrow=True)

    # what goes into each GPU: a whole prompt on the left, one new token on the right
    f.text(G0 - 104, top + 28, "next prompt in" if step == 6 else "prompt in", "f-lbl small")
    for i in range(7):
        on = step <= 1 or step == 6
        f.rect(G0 - 104 + i * 18, top + 38, 14, 14, "f-cell hot" if on else "f-chip ghost")
    f.text(G0 + 34, top + 50, "S", "f-dim dS")
    f.text(G0 + 48, top + 50, "tokens", "f-lbl small mute")
    f.text(G1 - 104, top + 28, "newest token in", "f-lbl small")
    f.rect(G1 - 104, top + 38, 14, 14, "f-cell hot" if step >= 5 else "f-chip ghost")
    f.text(G1 - 82, top + 50, "1", "f-dim d1")
    f.text(G1 - 68, top + 50, "token per pass", "f-lbl small mute")

    # where K and V are
    here = "held" if step in (1, 2, 3) else "ghost"
    there = "held" if step >= 4 else "ghost"
    rows = {5: 8, 6: 9}.get(step, 7)
    for y, name in ((ky, "K"), (vy, "V")):
        kv(f, G0, y, name, 7, here, new=7 if step == 1 else 0)
        if step == 3:
            kv(f, LINK, y, name, 7, "moving")
        kv(f, G1, y, name, rows, there, new=1 if step >= 5 else 0)
    if step == 3:
        f.text(LINK, vy + 7 * ROW + 36, "every layer's K and V", "f-lbl small", "middle")

    # the answer as the user sees it: the first token comes from GPU 0, the rest from GPU 1
    f.text(LINK - 72, ay + 12, "the answer", "f-lbl small", "end")
    written = {2: 1, 3: 1, 4: 1, 5: 2, 6: 3}.get(step, 0)
    for i in range(7):
        cls = "f-chip ghost"
        if i < written:
            cls = "f-cell hot" if i == written - 1 and step in (2, 5, 6) else "f-cell cached"
        f.rect(LINK - 62 + i * 18, ay, 14, 14, cls)
    if step == 2:
        f.wire([(G0, bottom), (G0, ay + 26), (LINK - 55, ay + 26), (LINK - 55, ay + 15)])
    if step >= 5:
        x = LINK - 55 + (written - 1) * 18
        f.wire([(G1, bottom), (G1, ay + 26), (x, ay + 26), (x, ay + 15)])
    return f


def handoff_frames(r: dict) -> list[tuple[Fig, str]]:
    captions = [
        "A prompt arrives at GPU 0. GPU 1 has no part in reading it.",
        f"Prefill. GPU 0 reads the whole prompt in one pass ({ms(r['prefill_ms'])} ms for "
        f"{r['tokens']:,} tokens) and fills K and V, one row per token, in every layer.",
        "The last row of scores gives the first token of the answer, which goes to the user at once.",
        f"The handoff. Every layer's K and V are copied across the link: {mb(r['bytes'])} MB in "
        f"{ms(r['move_ms'])} ms.",
        "GPU 1 now holds the cache. GPU 0 forgets its copy and is free again.",
        f"Decode. GPU 1 adds one row per token ({ms(r['decode_ms'])} ms each) and never sees "
        "a prompt.",
        "The next prompt is read on GPU 0 while GPU 1 keeps writing. Neither waits for the other.",
    ]
    return [(handoff(i), c) for i, c in enumerate(captions)]


# Two pools, as boxes and wires

def pools() -> Fig:
    f = Fig(740, 304, "Requests go to a prefill pool, caches move to a decode pool")
    f.box(14, 118, 104, 56, "requests", "prompts", big=True)
    f.rect(160, 40, 210, 212, "f-panel")
    f.tag(160, 18, "prefill pool")
    f.rect(474, 40, 210, 212, "f-panel")
    f.tag(474, 18, "decode pool")
    for i in range(2):
        f.box(178, 70 + i * 84, 174, 56, f"GPU {i}", "one prompt per pass")
    for i in range(3):
        f.box(492, 54 + i * 64, 174, 48, f"GPU {i + 2}", "many answers per pass")
    f.wire([(118, 146), (159, 146)])
    f.rect(390, 128, 64, 36, "f-cell hot")
    f.text(422, 151, "K, V", "f-lbl", "middle")
    f.wire([(370, 146), (389, 146)])
    f.wire([(454, 146), (473, 146)])
    f.text(422, 116, "the cache", "f-lbl small", "middle")
    f.text(422, 184, "moves", "f-lbl small", "middle")
    f.wire([(265, 252), (265, 284), (730, 284)])
    f.text(280, 278, "the first token of each answer, straight to the user", "f-lbl small mute")
    f.wire([(684, 146), (730, 146)])
    f.text(692, 136, "tokens", "f-lbl small mute")
    return f


# Horizontal grouped bars, used by every measured comparison in the chapter

def hbars(label: str, groups: list, legend: list, unit: str = "ms", x0: int = 190,
          w: int = 370) -> Fig:
    """groups: [(row label, [(value, bar class, note), ...])]. legend: [(bar class, text)]."""
    top = charts.nice_max(max(v for _, bars in groups for v, _, _ in bars))
    bh = 18
    per = [len(bars) * (bh + 4) + 18 for _, bars in groups]
    f = Fig(720, 30 + sum(per) + 26 * len(legend) + 14, label)
    y = 30
    for (name, bars), height in zip(groups, per, strict=True):
        f.text(x0 - 14, y + (height - 18) / 2 + 3, name, "f-lbl", "end")
        for j, (value, cls, note) in enumerate(bars):
            length = max(w * value / top, 2)
            f.rect(x0, y + j * (bh + 4), length, bh, cls)
            f.text(x0 + length + 8, y + j * (bh + 4) + 14, note or f"{ms(value)} {unit}",
                   "f-tick strong")
        y += height
    f.line(x0, 22, x0, y - 12, "f-axis")
    for i, (cls, text) in enumerate(legend):
        f.swatch(x0, y + 10 + i * 26, cls, text)
    return f


def batch_gain(r: dict) -> Fig:
    """Tokens per second against batch size, each phase relative to its own batch of one."""
    groups = []
    for key in ("prefill", "decode"):
        base = r[key][0]["tokens_per_s"]
        cls = "f-bar ink" if key == "prefill" else "f-bar"
        for row in r[key]:
            gain = row["tokens_per_s"] / base
            groups.append((f"{key}, batch of {row['batch']}",
                           [(gain, cls, f"{gain:.1f} times, {row['tokens_per_s']:,.0f} tokens/s")]))
    return hbars("What a bigger batch buys each phase", groups,
                 [("f-bar ink", "prefill: tokens per second, relative to one prompt per pass"),
                  ("f-bar", "decode: tokens per second, relative to one sequence per pass")],
                 w=290)


def transfer(rows: list) -> Fig:
    groups = [(f"{row['tokens']:,} tokens", [(row["prefill_ms"], "f-bar ink", None),
                                             (row["via_host_ms"], "f-box", None),
                                             (row["direct_ms"], "f-bar", None)]) for row in rows]
    return hbars("Time to compute a cache and time to copy it", groups,
                 [("f-bar ink", "prefill: computing the cache"),
                  ("f-box", "copying it through the host's memory"),
                  ("f-bar", "copying it GPU to GPU")], x0=130)


def link_speeds(row: dict, links: list) -> Fig:
    """Time to move one cache over links of several speeds, against recomputing it."""
    groups = [("compute it again (prefill)", [(row["prefill_ms"], "f-bar ink", None)])]
    groups += [(name, [(row["bytes"] / GB / speed * 1000, cls, None)]) for name, speed, cls in links]
    return hbars(f"Moving the cache of a {row['tokens']:,}-token prompt over different links",
                 groups, [("f-bar ink", "not moving it at all: the second GPU reads the prompt itself"),
                          ("f-bar", "moving it, measured on this server"),
                          ("f-box", "moving it, worked out from the measured bytes and the link's speed")],
                 x0=230)


def ways_bars(r: dict) -> Fig:
    groups = [(way, [(s["ttft_p95_ms"], "f-bar ink", None), (s["worst_gap_ms"], "f-bar", None)])
              for way, s in r["ways"].items()]
    return hbars("Time to first token and worst silence, three ways of serving", groups,
                 [("f-bar ink", "time to first token, 95th percentile"),
                  ("f-bar", "the longest silence any user sat through")])


def pool_bars(r: dict) -> Fig:
    groups = []
    for mix, rows in r["mixes"].items():
        for pools_, s in rows.items():
            p, d = pools_.split("+")
            cls = "f-bar ink" if MIXES[mix] == "prompts" else "f-bar"
            groups.append((f"{p} prefill + {d} decode", [(s["ttft_p95_ms"], cls, None)]))
    return hbars("Time to first token for three ways of dividing four GPUs", groups,
                 [("f-bar ink", "long prompts, short answers: 95th percentile time to first token"),
                  ("f-bar", "short prompts, long answers: 95th percentile time to first token")])


def _bars(label, xlabels, values, ylabel, xlabel, fmt="{:.0f}") -> Fig:
    """A bar chart like charts.bar_chart, with the top of the scale chosen so that no value
    label lands on a gridline."""
    _, (_, _, base, ceiling) = charts._frame("", "", "", 1)
    span = base - ceiling  # height of the plot area that charts._frame draws
    step = 10 ** math.floor(math.log10(max(values)))
    tops = [m * step for m in (1, 1.2, 1.6, 2, 2.4, 3, 4, 5, 6, 8, 10, 12) if m * step >= max(values)]

    def clear(top):  # a label occupies 5 to 17 px above its bar
        return not any(span * v / top + 5 < span * i / 4 < span * v / top + 17
                       for v in values for i in range(1, 5))

    top = next((t for t in tops if clear(t)), tops[0])
    f, (x0, x1, y0, y1) = charts._frame(label, ylabel, xlabel, top)
    slot = (x1 - x0) / len(values)
    for i, (lab, v) in enumerate(zip(xlabels, values, strict=True)):
        bh = (y0 - y1) * v / top
        bx = x0 + i * slot + slot * 0.22
        f.rect(bx, y0 - bh, slot * 0.56, bh, "f-bar")
        f.text(bx + slot * 0.28, y0 - bh - 7, fmt.format(v), "f-tick strong", "middle")
        f.text(bx + slot * 0.28, y0 + 18, lab, "f-tick", "middle")
    return f


def links_for(host_rate: float, nvlink_rate: float) -> list:
    """(name, GB per second, bar class). Network speeds are the nominal rate of the link."""
    return [("GPU to GPU (NVLink)", nvlink_rate, "f-bar"),
            ("through host memory", host_rate, "f-bar"),
            ("100 Gb/s network", 100 / 8, "f-box"),
            ("25 Gb/s network", 25 / 8, "f-box"),
            ("10 Gb/s network", 10 / 8, "f-box")]


def figures(result) -> dict:
    two = result("a100", CH, "01_two_phases")
    tr = result("a100", CH, "03_transfer_time")
    bits = result("a100", CH, "04_shrink_cache")["rows"]
    ways = result("a100", CH, "05_split_vs_shared")
    pool = result("a100", CH, "06_pool_ratio")
    row = next(r for r in tr["rows"] if r["tokens"] == 4096)
    links = links_for(row["bytes"] / GB / row["via_host_ms"] * 1000,
                      row["bytes"] / GB / row["direct_ms"] * 1000)
    return {
        "c11_batch": batch_gain(two),
        "c11_pools": pools(),
        "c11_handoff_still": handoff(3),
        "c11_three_steps": flow("One request on two GPUs", [
            ("Prefill on GPU 0", "the whole prompt, in one pass"),
            ("Copy K and V to GPU 1", "every layer, across the link"),
            ("Decode on GPU 1", "one token per pass, with the cache")]),
        "c11_transfer": transfer(tr["rows"]),
        "c11_links": link_speeds(row, links),
        "c11_bits": _bars(
            "Time to send a cache at 16, 8 and 4 bits per value over a fast link",
            [f"{r['bits']} bits" for r in bits],
            [r["shrink_ms"] + r["copy_ms"] + r["restore_ms"] for r in bits],
            "ms to shrink, copy and restore", "bits per value on the link", fmt="{:.1f}"),
        "c11_serve": flow("One request on a prefill GPU", [
            ("Prefill pass", "one whole prompt, alone on its GPU"),
            ("First token", "from the last row, to the user"),
            ("Choose a decode GPU", "the one with the fewest conversations"),
            ("Move the cache", "K and V of every layer")]),
        "c11_ways": ways_bars(ways),
        "c11_ratio": pool_bars(pool),
    }


def animations(result) -> dict:
    return {"c11_handoff": handoff_frames(result("a100", CH, "02_handoff"))}


PANELS = {
    "c11_three_steps": ("c11_three_steps", "code/11-prefill-decode-split/02_handoff.py",
                        ("t0 = now()", "t3 = now()"),
                        {1: ["gpu0(ids", "first = pick(out)"],
                         2: ["move_cache(out.cache"],
                         3: ['first.to("cuda:1")', "decode(gpu1"]}, "code-wide"),
    "c11_serve": ("c11_serve", "code/11-prefill-decode-split/split.py",
                  ("if p_start <= d_start[d]", "p_clock[p] = landed"),
                  {1: ["# A prefill pass", "# with the GPU", "pending.pop(0)", "work = [(0",
                       "timed_pass(src", "r.fed = ", "done = p_start"],
                   2: ["# The first token", "r.give(picked[0]"],
                   3: ["# Routing", "# the fewest", "to = min(", "dst = decoders",
                       "r.slot = free[to]"],
                   4: ["# The handoff", "# until the copy", "timed_move(", "move_ms, moved",
                       "src.release(0)", "r.last = r.last.to", "landed = done",
                       "landing[to].append", "p_clock[p] = "]}, "code-wide"),
}

LISTINGS = {
    "c11_move_cache": ("code/11-prefill-decode-split/02_handoff.py", "move_cache"),
    "c11_move_slots": ("code/11-prefill-decode-split/split.py", "move_cache"),
    "c11_decode_pass": ("code/11-prefill-decode-split/split.py",
                        ("# A decode pass", "unfinished -= 1")),
    "c11_shrink": ("code/11-prefill-decode-split/shrink.py", "shrink"),
    "c11_restore": ("code/11-prefill-decode-split/shrink.py", "restore"),
}

OUTPUTS = {
    "c11_two_phases": ("a100", CH, "01_two_phases"),
    "c11_handoff": ("a100", CH, "02_handoff"),
    "c11_transfer": ("a100", CH, "03_transfer_time"),
    "c11_shrink": ("a100", CH, "04_shrink_cache"),
    "c11_ways": ("a100", CH, "05_split_vs_shared"),
    "c11_ratio": ("a100", CH, "06_pool_ratio"),
    "c11_spark": ("spark", CH, "02_handoff"),
}


def variables(result) -> dict:
    two = result("a100", CH, "01_two_phases")
    spark = result("spark", CH, "01_two_phases")
    hand = result("a100", CH, "02_handoff")
    tr = result("a100", CH, "03_transfer_time")
    bits = {r["bits"]: r for r in result("a100", CH, "04_shrink_cache")["rows"]}
    shrink = result("a100", CH, "04_shrink_cache")
    ways = result("a100", CH, "05_split_vs_shared")
    pool = result("a100", CH, "06_pool_ratio")
    per_token = hand["bytes"] / hand["tokens"]

    def phases(r):
        pf, dc = r["prefill"], r["decode"]
        return {"prompt": f"{r['prompt']:,}", "context": r["context"],
                "prefill_gain": f"{pf[-1]['tokens_per_s'] / pf[0]['tokens_per_s']:.1f}",
                "decode_gain": f"{dc[-1]['tokens_per_s'] / dc[0]['tokens_per_s']:.0f}",
                "prefill_batch": pf[-1]["batch"],
                "prefill_slower": f"{pf[-1]['ms'] / pf[0]['ms']:.0f}", "decode_batch": dc[-1]["batch"],
                "prefill_rate": f"{pf[-1]['tokens_per_s']:,.0f}",
                "prefill_rate1": f"{pf[0]['tokens_per_s']:,.0f}",
                "decode_rate": f"{dc[-1]['tokens_per_s']:,.0f}",
                "decode_rate1": f"{dc[0]['tokens_per_s']:.0f}",
                "decode_ms1": ms(dc[0]["ms"]), "decode_ms": ms(dc[-1]["ms"]),
                "prefill_ms1": ms(pf[0]["ms"]), "prefill_ms": ms(pf[-1]["ms"]),
                "cache_gb": f"{dc[-1]['cache_gb']:.1f}",
                # bytes of cache that prefill produces each second
                "cache_gb_per_s": f"{pf[0]['tokens_per_s'] * per_token / GB:.1f}"}

    def row(r):
        rate = r["bytes"] / GB / r["direct_ms"] * 1000
        return {"mb": mb(r["bytes"]), "prefill": ms(r["prefill_ms"]), "direct": ms(r["direct_ms"]),
                "one_piece": f"{r['one_piece_ms']:.2f}", "host": ms(r["via_host_ms"]),
                "direct_rate": f"{rate:.0f}",
                "one_rate": f"{r['bytes'] / GB / r['one_piece_ms'] * 1000:.0f}",
                "host_rate": f"{r['bytes'] / GB / r['via_host_ms'] * 1000:.1f}",
                "share": f"{100 * r['direct_ms'] / r['prefill_ms']:.1f}",
                "host_share": f"{100 * r['via_host_ms'] / r['prefill_ms']:.0f}",
                "net10": ms(r["bytes"] / GB / 1.25 * 1000),
                "net25": ms(r["bytes"] / GB / 3.125 * 1000),
                "net100": ms(r["bytes"] / GB / 12.5 * 1000)}

    def way(s):
        return {"ttft": ms(s["ttft_mean_ms"]), "p95": ms(s["ttft_p95_ms"]),
                "tpot": ms(s["tpot_mean_ms"]), "worst": ms(s["worst_gap_ms"]),
                "second": ms(s["second_token_ms"]), "good": s["good"],
                "goodput": f"{s['goodput_per_s']:.1f}", "tps": f"{s['tokens_per_s']:.0f}"}

    sp = ways["ways"]["split"]
    v = {
        "a100": phases(two), "spark": phases(spark),
        "hand": {"tokens": f"{hand['tokens']:,}", "steps": hand["steps"], "same": hand["same"],
                 "mb": mb(hand["bytes"]), "move": ms(hand["move_ms"]),
                 "prefill": ms(hand["prefill_ms"]), "decode": ms(hand["decode_ms"]),
                 "per_token_kb": f"{per_token / 1024:.0f}"},
        "tr": {"tensors": tr["tensors"], "prefill_rate": f"{tr['prefill_gb_per_s']:.1f}",
               "prefill_rate_gbit": f"{tr['prefill_gb_per_s'] * 8:.0f}",
               **{f"s{r['tokens']}": row(r) for r in tr["rows"]}},
        "bits": {"tokens": f"{shrink['tokens']:,}", "steps": shrink["steps"],
                 "items": shrink["items"], "shelf": shrink["shelf"],
                 **{f"b{b}": {"mb": mb(r["bytes"]), "shrink": ms(r["shrink_ms"]),
                              "copy": ms(r["copy_ms"]), "restore": ms(r["restore_ms"]),
                              "total": ms(r["shrink_ms"] + r["copy_ms"] + r["restore_ms"]),
                              "same": r["same"], "change": f"{r['score_change']:.2f}",
                              "right": "right" if r["right"] else "wrong",
                              "pays": f"{r['pays_below_gb_per_s']:.0f}" if b < 16 else "",
                              "pays_gbit": f"{r['pays_below_gb_per_s'] * 8:.0f}" if b < 16 else ""}
                    for b, r in bits.items()}},
        "ways": {"requests": ways["requests"], "rate": f"{ways['rate']:g}", "long": ways["long"],
                 "budget": ways["budget"], "same": ways["same_answers"],
                 "ttft_target": ways["ttft_target_ms"], "gap_target": ways["gap_target_ms"],
                 "seconds": f"{ways['seconds']:.1f}",
                 **{WAYS[k]: way(s) for k, s in ways["ways"].items()},
                 "handoff_gb": f"{sp['handoff_bytes'] / GB:.1f}",
                 "handoff_max_mb": mb(sp["handoff_max_bytes"]),
                 "handoff_max_ms": ms(sp["handoff_max_ms"]),
                 "handoff_mean_ms": ms(sp["handoff_mean_ms"]),
                 "prefill_busy": f"{100 * sp['prefill_busy']:.0f}"},
        "ratio": {"requests": pool["requests"], "rate": f"{pool['rate']:g}",
                  **{MIXES[mix]: {
                      "demand": f"{list(rows.values())[-1]['prefill_demand']:.2f}",
                      **{f"p{k.replace('+', 'd')}": {**way(s)} for k, s in rows.items()}}
                     for mix, rows in pool["mixes"].items()}},
    }
    return {"c11": v}
