"""Chapter 16, choosing the next token: figures, the animation, code panels, outputs, numbers."""

from __future__ import annotations

import math

from bookkit import charts
from bookkit.figures import flow
from bookkit.svg import Fig

CH = "16-choosing-the-next-token"
CODE = f"code/{CH}"
MAIN, OTHER = "spark", "a100"
WORKED = [2.0, 1.0, 0.0, -1.0]  # the four scores of the worked example in the text


# ---------------------------------------------------------------- small helpers


def ms(v: float) -> str:
    return f"{v:.0f}" if v >= 100 else f"{v:.1f}" if v >= 1 else f"{v:.2f}" if v >= 0.1 else f"{v:.3f}"


def pct(share: float) -> str:
    v = share * 100
    if v < 0.00005:
        return "0"
    if 99.5 <= v < 99.95:  # nearly all is not all: do not round it up to 100
        return f"{math.floor(v * 10) / 10:.1f}"
    return f"{v:.0f}" if v >= 10 else f"{v:.1f}" if v >= 1 else f"{v:.2f}" if v >= 0.01 else f"{v:.4f}"


def two_figures(v: float) -> str:
    """A large ratio rounded to two significant figures, so it does not claim more than it knows."""
    return f"{float(f'{v:.2g}'):,.0f}"


def softmax(scores: list[float], T: float = 1.0) -> list[float]:
    e = [math.exp(s / T) for s in scores]
    return [x / sum(e) for x in e]


def word(token: str, limit: int = 10) -> str:
    """A token as it can be shown in a small box: its spaces and line breaks made visible."""
    shown = token.replace("\n", "\\n").strip() or "(space)"
    return shown if len(shown) <= limit else shown[:limit - 1] + "."


def _hbars(label, rows, scale_max, w=700, name_w=250, note=""):
    """Horizontal bars on one scale. rows: (name, value, text beside the bar, css class)."""
    bar_h, gap, x0 = 24, 10, name_w + 10
    f = Fig(w, 16 + len(rows) * (bar_h + gap) + (22 if note else 0), label)
    room = w - x0 - 190
    for i, (name, value, text, cls) in enumerate(rows):
        y = 12 + i * (bar_h + gap)
        f.text(name_w, y + 17, name, "f-lbl small", "end")
        f.rect(x0, y, max(1.5, room * value / scale_max), bar_h, cls)
        f.text(x0 + max(1.5, room * value / scale_max) + 10, y + 17, text, "f-tick strong")
    if note:
        f.text(x0, f.h - 6, note, "f-lbl small mute")
    return f


def _lines(label, xlabels, series, ylabel, xlabel):
    """Like charts.line_chart, with the names in the top margin so close lines stay readable."""
    ymax = charts.nice_max(max(max(v) for _, v, _ in series))
    f, (x0, x1, y0, y1) = charts._frame(label, ylabel, xlabel, ymax)
    xs = [x0 + 30 + i * (x1 - x0 - 60) / (len(xlabels) - 1) for i in range(len(xlabels))]
    for x, lab in zip(xs, xlabels, strict=True):
        f.text(x, y0 + 18, lab, "f-tick", "middle")
    for _, values, cls in series:
        ys = [y0 - (y0 - y1) * v / ymax for v in values]
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys, strict=True))
        f.o.append(f'<polyline points="{pts}" class="f-series {cls}"/>')
        for x, y in zip(xs, ys, strict=True):
            f.o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" class="f-dot {cls}"/>')
    x = x1
    for name, _, cls in reversed(series):
        w = 6.9 * len(name)
        f.text(x, 16, name, "f-tick strong", "end")
        f.o.append(f'<line x1="{x - w - 28:g}" y1="12" x2="{x - w - 6:g}" y2="12" class="f-series {cls}"/>')
        x -= w + 46
    return f


# ---------------------------------------------------------------- diagrams


def last_row() -> Fig:
    """The model's part ends at a row of scores. Choosing a token from it is a separate step."""
    f = Fig(720, 214, "The last row of scores becomes one token")
    f.rect(20, 56, 120, 70, "f-box dark")
    f.text(80, 96, "model", "f-lbl head inv", "middle")
    f.wire([(140, 91), (178, 91)])
    f.tag(180, 34, "scores")
    heights = [8, 30, 12, 5, 44, 9, 18, 6, 3, 12, 7, 24, 4, 9, 5, 3, 15, 6, 4, 8, 3, 5]
    for i, h in enumerate(heights):
        f.rect(180 + i * 10, 122 - h, 8, h, "f-cell hot" if i == 4 else "f-cell waste")
    f.line(180, 122, 400, 122, "f-edge eV")
    f.text(290, 142, "V", "f-dim dV", "middle")
    f.text(290, 162, "one score for every token of the vocabulary", "f-lbl small mute", "middle")
    f.wire([(408, 91), (452, 91)])
    f.rect(454, 66, 120, 50, "f-box")
    f.text(514, 88, "choose", "f-lbl", "middle")
    f.text(514, 106, "this chapter", "f-lbl small mute", "middle")
    f.wire([(574, 91), (616, 91)])
    f.rect(618, 76, 84, 30, "f-chip hot")
    f.text(660, 96, "one token", "f-lbl small", "middle")
    f.wire([(660, 106), (660, 200), (80, 200), (80, 127)])
    f.text(370, 192, "fed back in, to produce the next row of scores", "f-lbl small mute", "middle")
    return f


def temperature_fig(d: dict) -> Fig:
    """The ten likeliest tokens of the open prompt at three temperatures, on one scale."""
    words, by_T = d["words"], d["by_temperature"]
    temps = list(by_T)
    row, x_lab, pw, gap = 22, 118, 170, 28
    f = Fig(720, 62 + 10 * row + 30, "How temperature reshapes the same scores")
    top = max(max(by_T[t]["probs"]) for t in temps)
    for c, t in enumerate(temps):
        x = x_lab + 10 + c * (pw + gap)
        f.tag(x, 8, f"T = {t}")
        f.line(x, 38, x, 44 + 10 * row, "f-axis")
        for i, p in enumerate(by_T[t]["probs"]):
            y = 44 + i * row
            f.rect(x, y, max(1.5, (pw - 44) * p / top), row - 6, "f-bar" if i == 0 else "f-bar ink")
            if i == 0:
                f.text(x + (pw - 44) * p / top + 6, y + 13, f"{pct(p)}%", "f-tick strong")
        f.text(x, 44 + 10 * row + 22, f"entropy {by_T[t]['entropy_bits']:.1f} bits", "f-lbl small mute")
    for i, w in enumerate(words):
        f.text(x_lab, 44 + i * row + 13, word(w, 14), "f-mono", "end")
    return f


def cut_fig(data: dict, k: int, p: float) -> Fig:
    """Sorted probabilities of two prompts, with where top-k and the nucleus cut them."""
    n, bw, x0 = 40, 12.5, 196
    f = Fig(720, 372, "Where top-k and top-p cut the sorted probabilities")
    for r, (key, title) in enumerate((("sure", "the model is sure"), ("open", "many tokens fit"))):
        d = data[key]
        y0, tall = 150 + r * 176, 96  # baseline of this strip, height of its tallest bar
        probs, nucleus = d["sorted_probs"], d["nucleus_size"]
        f.text(20, y0 - tall + 6, title, "f-lbl")
        f.text(20, y0 - tall + 26, f"top token: {pct(probs[0])}%", "f-lbl small mute")
        f.text(20, y0 - tall + 44, f"nucleus: {nucleus:,} token{'s' if nucleus > 1 else ''}", "f-lbl small mute")
        f.text(20, y0 - tall + 62, f"top {k} hold {pct(d['top_k_mass'])}%", "f-lbl small mute")
        for i, pr in enumerate(probs[:n]):
            h = max(1.5, tall * pr / probs[0])
            f.rect(x0 + i * bw, y0 - h, bw - 3, h, "f-cell hot" if i < nucleus else "f-cell waste")
        f.line(x0 - 4, y0, x0 + n * bw, y0, "f-axis")
        xk = x0 + k * bw - 1.5
        f.line(xk, y0 - tall - 6, xk, y0 + 6, "f-axis")
        f.text(xk + 5, y0 - tall + 2, f"top-k = {k} cuts here", "f-tick strong")
        if nucleus > n:
            f.text(x0 + n * bw, y0 + 20, f"the nucleus runs on to rank {nucleus:,}", "f-tick", "end")
        else:
            f.text(x0, y0 + 20, f"the nucleus ends at rank {nucleus}", "f-tick")
    f.swatch(x0, 20, "f-cell hot", f"kept by top-p = {p}")
    f.swatch(x0 + 200, 20, "f-cell waste", "removed by top-p")
    f.text(x0 + n * bw, 360, "the 40 likeliest tokens, likeliest on the left", "f-tick", "end")
    return f


def beam_frame(small: dict, prompt: str, k: int) -> Fig:
    """Frame k of the beam search: the first k steps of the trace, the newest in marigold."""
    trace = small["trace"]
    n, W = len(trace), small["width"]
    cw, ch, pitch, x0, y0 = 78, 28, 56, 138, 56
    f = Fig(720, y0 + W * pitch + 34, "Beam search, step by step")
    f.rect(14, y0 + pitch - 10, 100, 48, "f-box soft")
    f.tag(14, y0 + pitch - 32, "prompt")
    f.text(64, y0 + pitch + 12, "the prompt,", "f-lbl small", "middle")
    f.text(64, y0 + pitch + 28, "one row", "f-lbl small", "middle")
    for c in range(n):
        f.text(x0 + c * (cw + 18) + cw / 2, 28, f"step {c + 1}", "f-tick", "middle")
    # The winner's line of parents, shown on the last frame.
    winner = [0] * n
    for c in range(n - 1, 0, -1):
        winner[c - 1] = trace[c]["parent"][winner[c]]
    final = k > n
    for c in range(min(k, n), n):  # places the search has not reached yet
        for b in range(W):
            f.rect(x0 + c * (cw + 18), y0 + b * pitch, cw, ch, "f-cell mask")
    if k == 0:
        f.wire([(114, y0 + pitch + 14), (x0 - 2, y0 + pitch + 14)])
    for c in range(min(k, n)):
        step = trace[c]
        x = x0 + c * (cw + 18)
        alive = set(trace[c + 1]["parent"]) if c + 1 < min(k, n) else set(range(W))
        for b in range(W):
            y = y0 + b * pitch
            px, py = (114, y0 + pitch + 14) if c == 0 else (x - 18, y0 + step["parent"][b] * pitch + ch / 2)
            f.wire([(px, py), (x - 1, y + ch / 2)], arrow=False)
            hot = (c == k - 1 and not final) or (final and winner[c] == b)
            cls = "f-chip hot" if hot else "f-chip" if b in alive else "f-chip ghost"
            f.rect(x, y, cw, ch, cls)
            f.text(x + cw / 2, y + 19, word(step["token"][b]), "f-mono", "middle")
            if c == min(k, n) - 1:
                f.text(x + cw / 2, y + ch + 15, f"{step['total'][b]:.2f}", "f-tick strong", "middle")
    f.text(14, f.h - 8, "a number under a box is the log-probability of that whole beam; "
           "a dashed box was dropped; grey is still to come", "f-lbl small mute")
    return f


def beam_captions(small: dict) -> list[str]:
    trace, W = small["trace"], small["width"]
    caps = ["The prompt goes through the model once, as a single row."]
    for c, step in enumerate(trace):
        if c == 0:
            caps.append(f"Step 1: the {W} likeliest first tokens become {W} beams.")
            continue
        kept = len(set(step["parent"]))
        gone = W - kept
        text = (f"Step {c + 1}: {W} * V candidates are ranked together and the best {W} kept. "
                + ("Every beam survives." if gone == 0 else
                   f"{gone} beam{'s' if gone > 1 else ''} had no extension good enough and "
                   f"{'were' if gone > 1 else 'was'} dropped."))
        caps.append(text)
    caps.append("The best beam is read back through its parents.")
    return caps


def blocks_fig(cost: list[dict], context: int, block: int, kb_per_token: float) -> Fig:
    """Cache blocks held by the beams: a private copy each, or identical blocks stored once."""
    rows = []
    mb = block * kb_per_token / 1024
    for r in (r for r in cost if r["context"] == context and r["width"] > 1):
        rows.append((f"{r['width']} beams, a copy each", r["blocks_own"],
                     f"{r['blocks_own']:,} blocks, {r['blocks_own'] * mb:,.0f} MB", "f-bar ink"))
        rows.append((f"{r['width']} beams, blocks shared", r["blocks_shared"],
                     f"{r['blocks_shared']:,} blocks, {r['blocks_shared'] * mb:,.0f} MB", "f-bar"))
    return _hbars("Cache blocks held by beams, with and without sharing", rows,
                  max(v for _, v, _, _ in rows), name_w=210)


def fsm_fig() -> Fig:
    """The grammar of the chapter as a state machine over characters."""
    f = Fig(720, 190, "The grammar as a state machine")
    y, h = 84, 40
    parts = [(18, 112, '{"name": "', "exactly"), (164, 128, "letter or space", "1 to 12 times"),
             (326, 112, '", "age": ', "exactly"), (472, 84, "digit", "1 to 3 times"),
             (590, 40, "}", ""), (664, 40, "end", "")]
    for i, (x, w, label, sub) in enumerate(parts):
        loop = "times" in sub
        cls = "f-box dark" if label == "end" else "f-chip hot" if loop else "f-box"
        f.rect(x, y, w, h, cls)
        f.text(x + w / 2, y + 25, label, "f-lbl inv" if label == "end" else "f-mono", "middle")
        if sub:
            f.text(x + w / 2, y + h + 20, sub, "f-lbl small mute", "middle")
        if loop:  # an arrow that leaves the box and comes back: one more of the same
            f.wire([(x + w - 26, y), (x + w - 26, y - 26), (x + 26, y - 26), (x + 26, y - 1)])
            f.text(x + w / 2, y - 34, "one more", "f-lbl small", "middle")
        if i < len(parts) - 1:
            f.wire([(x + w, y + h / 2), (parts[i + 1][0] - 1, y + h / 2)])
    f.text(18, 30, "read left to right, one character at a time", "f-lbl small mute")
    f.text(18, 178, "white: a fixed run of characters. marigold: where the model has a choice. "
           "Stopping is legal only at the end.", "f-lbl small mute")
    return f


def mask_steps_fig(log: list[dict], vocabulary: int) -> Fig:
    """Every step of one constrained answer: the token, how many were legal, what the model gave them."""
    steps = [s for s in log if not s["token"].startswith("<|")]
    row, x_tok, x_a, x_b, wa, wb = 22, 150, 170, 490, 190, 140
    f = Fig(720, 56 + len(steps) * row + 10, "Legal tokens at every step of a constrained answer")
    f.text(x_tok, 20, "token chosen", "f-tick", "end")
    f.text(x_a, 20, "legal tokens (bar on a log scale)", "f-tick")
    f.text(x_b, 20, "probability the model gave", "f-tick")
    for i, s in enumerate(steps):
        y = 34 + i * row
        f.text(x_tok, y + 13, repr(s["token"])[1:-1].replace(" ", "\u2423")[:16], "f-mono", "end")
        frac = math.log10(s["allowed"]) / math.log10(vocabulary) if s["allowed"] > 1 else 0
        f.rect(x_a, y, max(2, wa * frac), row - 6, "f-bar" if s["allowed"] > 3 else "f-bar ink")
        f.text(x_a + max(2, wa * frac) + 8, y + 13, f"{s['allowed']:,}", "f-tick strong")
        f.rect(x_b, y, max(1.5, wb * s["legal_mass"]), row - 6, "f-cell cached")
        f.rect(x_b, y, wb, row - 6, "f-chip ghost")
        f.text(x_b + wb + 8, y + 13, f"{s['legal_mass'] * 100:.0f}%", "f-tick strong")
    f.text(x_a, f.h - 4, "\u2423 is a space. A black bar is a step with at most 3 legal tokens.",
           "f-lbl small mute")
    return f


# ---------------------------------------------------------------- what the build collects


def figures(result) -> dict:
    dist = result(MAIN, CH, "01_distributions")
    cost = result(MAIN, CH, "03_sampler_cost")
    beam = result(MAIN, CH, "04_beam_search")
    con = result(MAIN, CH, "05_constrained_output")
    mem = result(MAIN, "02-kv-cache", "04_cache_memory")

    big = cost["rows"][-1]
    sampler_rows = [("one decode step (the model)", big["forward_ms"],
                     f"{ms(big['forward_ms'])} ms", "f-box soft")]
    sampler_rows += [(name, v, f"{ms(v)} ms, {pct(v / big['forward_ms'])}% of the step", "f-bar")
                     for name, v in big["samplers"].items()]
    sampler_rows.append(("top-p 0.9 on the CPU", big["top_p_cpu_ms"],
                         f"{ms(big['top_p_cpu_ms'])} ms, {pct(big['top_p_cpu_ms'] / big['forward_ms'])}%",
                         "f-bar ink"))
    widths = sorted({r["width"] for r in beam["cost"]})
    contexts = sorted({r["context"] for r in beam["cost"]})

    long = [r for r in beam["cost"] if r["context"] == contexts[-1]]

    def series(key, scale=1.0):
        return [(f"context {S:,}", [r[key] * scale for r in beam["cost"] if r["context"] == S],
                 "ab"[i]) for i, S in enumerate(contexts)]

    one = con["fast"]["step_ms"]
    mask_rows = [("one decode step (the model)", one, f"{ms(one)} ms", "f-bar ink"),
                 ("mask worked out on the spot", con["slow"]["mask_ms"],
                  f"{ms(con['slow']['mask_ms'])} ms", "f-bar"),
                 ("mask looked up in the table", con["fast"]["mask_ms"],
                  f"{ms(con['fast']['mask_ms'])} ms", "f-bar")]
    return {
        "c16_last_row": last_row(),
        "c16_chain": flow("The order in which the filters are applied", [
            ("Penalise repeats", "lower tokens already written"),
            ("Temperature", "divide every score by T"),
            ("Top-k", "keep the k highest"),
            ("Top-p", "keep the nucleus"),
            ("Choose", "softmax and draw, or the top one")]),
        "c16_temperature": temperature_fig(dist["prompts"]["open"]),
        "c16_cut": cut_fig(dist["prompts"], dist["k"], dist["p"]),
        "c16_sampler_cost": _hbars(
            "Time of each sampler for a batch of 32", sampler_rows,
            max(v for _, v, _, _ in sampler_rows), name_w=230),
        "c16_beam_step": _lines(
            "Time of the decode pass and of the cache reorder as beams are added",
            [str(w) for w in widths],
            [("decode pass", [r["step_ms"] for r in long], "a"),
             ("cache reorder", [r["reorder_ms"] for r in long], "b")], "ms per step", "beams"),
        "c16_beam_cache": _lines(
            "KV cache held as the number of beams grows",
            [str(w) for w in widths], series("cache_bytes", 1 / 2**20), "MB of KV cache", "beams"),
        "c16_blocks": blocks_fig(beam["cost"], contexts[-1], beam["block"],
                                 mem["bytes_per_token"] / 1024),
        "c16_fsm": fsm_fig(),
        "c16_mask_steps": mask_steps_fig(con["fast"]["log"], con["vocabulary"]),
        "c16_mask_cost": _hbars("Time of the grammar mask next to the decode step", mask_rows,
                                max(v for _, v, _, _ in mask_rows), name_w=230),
    }


def animations(result) -> dict:
    beam = result(MAIN, CH, "04_beam_search")
    small = beam["small"]
    caps = beam_captions(small)
    return {"c16_beam": [(beam_frame(small, beam["prompt"], k), caps[k]) for k in range(len(caps))]}


PANELS = {
    "c16_chain": ("c16_chain", f"{CODE}/samplers.py",
                  ("def filter_scores", "return greedy(scores) if T == 0"),
                  {1: ["penalty != 1.0", "penalise_repeats"],
                   2: ["T > 0", "apply_temperature"],
                   3: ["k > 0", "keep_top_k"], 4: ["p < 1.0", "keep_top_p"],
                   5: ["scores = filter_scores(", "return greedy(scores) if T == 0"]}, "code-wide"),
}

LISTINGS = {
    "c16_temperature": (f"{CODE}/samplers.py", "apply_temperature"),
    "c16_top_k": (f"{CODE}/samplers.py", "keep_top_k"),
    "c16_top_p": (f"{CODE}/samplers.py", "keep_top_p"),
    "c16_penalty": (f"{CODE}/samplers.py", "penalise_repeats"),
    "c16_draw": (f"{CODE}/samplers.py", "draw"),
    "c16_expand": (f"{CODE}/beams.py", "expand"),
    "c16_reorder": (f"{CODE}/beams.py", "reorder"),
    "c16_beam_loop": (f"{CODE}/04_beam_search.py", "beam_search"),
    "c16_grammar_step": (f"{CODE}/grammar.py", "step"),
    "c16_token_row": (f"{CODE}/grammar.py", "token_row"),
    "c16_masks": (f"{CODE}/05_constrained_output.py", ("def slow_mask", "return table[states]")),
    "c16_masked_loop": (f"{CODE}/05_constrained_output.py",
                        ("for _ in range(MAX_STEPS)", "states = table[states")),
}

OUTPUTS = {
    "c16_distributions": (MAIN, CH, "01_distributions"),
    "c16_generate": (MAIN, CH, "02_generate"),
    "c16_sampler_cost": (MAIN, CH, "03_sampler_cost"),
    "c16_beam_quality": (MAIN, CH, "04_beam_search", ("Part one", "log-probability of this text")),
    "c16_beam_cost": (MAIN, CH, "04_beam_search", ("Part two", "context 2048 | 8 beams")),
    "c16_constrained": (MAIN, CH, "05_constrained_output",
                        ("grammar:", "match the grammar exactly: 1 of 1")),
    "c16_constrained_cost": (MAIN, CH, "05_constrained_output",
                             ("one decode step, 1 sequence", "steps where the grammar left")),
}


def _beam_caution(q: dict) -> str:
    """The sentence about the rows between 1 and 8 beams, written from what the run found."""
    two, four = f"{q[2]['total_logp']:.2f}", f"{q[4]['total_logp']:.2f}"
    logps = [q[w]["total_logp"] for w in sorted(q)]
    if all(a <= b for a, b in zip(logps, logps[1:], strict=False)):
        return (f"Two beams reached {two} and four beams {four}. In this run every wider beam "
                "found a likelier text, and nothing guarantees that")
    return (f"Two beams reached {two} and four beams {four}, and more beams did not always "
            "mean a likelier text")


def _check_prose(v: dict, raw: dict) -> None:
    """Stop the build if a rerun has made a sentence of the chapter false."""
    gen, cost, beam, con = raw["gen"], raw["cost"], raw["beam"], raw["con"]
    rows = gen["rows"]
    q = {r["width"]: r for r in beam["quality"]}
    c = {(r["context"], r["width"]): r for r in beam["cost"]}
    b1, b32 = cost["rows"][0], cost["rows"][-1]
    claims = {
        "greedy repeats itself and the penalty stops it":
            rows[0]["repeated_trigrams"] > 0.1 > rows[1]["repeated_trigrams"]
            and rows[1]["mean_logp"] < rows[0]["mean_logp"],
        "temperature 1.5 alone is far less likely than temperature 1":
            rows[3]["mean_logp"] < rows[2]["mean_logp"] - 3,
        "top-k rescues temperature 1.5 and top-p does far less":
            rows[4]["mean_logp"] > rows[3]["mean_logp"] + 3 and rows[5]["mean_logp"] < rows[4]["mean_logp"] - 3
            and rows[5]["choices"] > 1000,
        "the whole chain is a few percent of a step for one sequence":
            b1["samplers"]["all of them"] < 0.05 * b1["forward_ms"],
        "top-p is the dearest filter in a batch, and far dearer on the CPU":
            max(b32["samplers"], key=b32["samplers"].get) in ("top-p 0.9, draw", "all of them")
            and b32["top_p_cpu_ms"] > 5 * b32["samplers"]["top-p 0.9, draw"],
        "a sort grows faster with the batch than the model's pass":
            b32["samplers"]["top-p 0.9, draw"] / b1["samplers"]["top-p 0.9, draw"]
            > 3 * b32["forward_ms"] / b1["forward_ms"],
        "eight beams find a likelier text than greedy": q[8]["total_logp"] > q[1]["total_logp"] + 1,
        "the cache is held once per beam": abs(c[(2048, 8)]["cache_bytes"] / c[(2048, 1)]["cache_bytes"] - 8) < 0.01,
        "the reorder and the pass grow with the context":
            c[(2048, 8)]["reorder_ms"] > 2 * c[(256, 8)]["reorder_ms"]
            and c[(2048, 8)]["step_ms"] > c[(256, 8)]["step_ms"],
        "shared blocks are barely more than one sequence":
            c[(2048, 8)]["blocks_shared"] < 1.15 * c[(2048, 1)]["blocks_own"],
        "free samples fail by a code fence or by line breaks, and by nothing else":
            sum(t.lstrip().startswith("```") for t in con["free"]["texts"]) == con["samples"] - con["free"]["parse"]
            and sum("\n" in t for t in con["free"]["texts"]) == con["samples"] - con["free"]["match"],
        "the mask makes every sample match and free sampling does not":
            con["held"]["match"] == con["samples"] > con["free"]["match"],
        "the walk costs about a decode pass or more, the lookup almost nothing":
            con["slow"]["mask_ms"] > 0.5 * con["fast"]["step_ms"]
            and con["fast"]["mask_ms"] < 0.02 * con["fast"]["step_ms"],
        "tens of thousands of tokens are legal inside the name":
            max(s["allowed"] for s in con["fast"]["log"]) > 20000,
    }
    false = [name for name, holds in claims.items() if not holds]
    if false:
        raise SystemExit(f"chapter 16 ({v}) says things the results no longer show: {false}")


def variables(result) -> dict:
    v: dict = {}
    for m in (MAIN, OTHER):
        dist = result(m, CH, "01_distributions")
        gen = result(m, CH, "02_generate")
        cost = result(m, CH, "03_sampler_cost")
        beam = result(m, CH, "04_beam_search")
        con = result(m, CH, "05_constrained_output")
        d: dict = {"vocabulary": f"{dist['prompts']['open']['vocabulary']:,}",
                   "k": dist["k"], "p": dist["p"]}
        for key, pr in dist["prompts"].items():
            d[key] = {
                "top_word": pr["words"][0].strip(), "top_pct": pct(pr["sorted_probs"][0]),
                "nucleus": f"{pr['nucleus_size']:,}", "nucleus_text": "1 token" if pr["nucleus_size"] == 1 else f"{pr['nucleus_size']:,} tokens", "top_k_pct": pct(pr["top_k_mass"]),
                "lost_pct": pct(1 - pr["top_k_mass"]),
                "above": f"{pr['above_1_in_1000']:,}",
                **{f"t{t.replace('.', '_')}": {"top_pct": pct(x["probs"][0]),
                                               "entropy": f"{x['entropy_bits']:.1f}"}
                   for t, x in pr["by_temperature"].items()}}
        d["gen"] = {"tokens": gen["new_tokens"]}
        for i, r in enumerate(gen["rows"]):
            d["gen"][f"r{i}"] = {"repeat_pct": pct(r["repeated_trigrams"]),
                                 "distinct": r["distinct_tokens"], "logp": f"{r['mean_logp']:.2f}",
                                 "choices": f"{r['choices']:,.0f}"}
        for r in cost["rows"]:
            fw = r["forward_ms"]
            worst = max(r["samplers"], key=r["samplers"].get)
            d[f"cost_b{r['batch']}"] = {
                "forward": ms(fw), "greedy": ms(r["samplers"]["greedy"]),
                "greedy_pct": pct(r["samplers"]["greedy"] / fw),
                "top_p": ms(r["samplers"]["top-p 0.9, draw"]),
                "top_p_pct": pct(r["samplers"]["top-p 0.9, draw"] / fw),
                "top_k": ms(r["samplers"]["top-k 50, draw"]),
                "top_k_pct": pct(r["samplers"]["top-k 50, draw"] / fw),
                "all": ms(r["samplers"]["all of them"]),
                "all_pct": pct(r["samplers"]["all of them"] / fw),
                "worst": worst, "cpu": ms(r["top_p_cpu_ms"]), "cpu_pct": pct(r["top_p_cpu_ms"] / fw),
                "cpu_over_gpu": f"{r['top_p_cpu_ms'] / r['samplers']['top-p 0.9, draw']:.0f}"}
        q = {r["width"]: r for r in beam["quality"]}
        d["beam"] = {"tokens": beam["new_tokens"], "block": beam["block"],
                     "small_width": beam["small"]["width"],
                     **{f"logp_w{w}": f"{r['total_logp']:.2f}" for w, r in q.items()},
                     "gain_w8": f"{q[8]['total_logp'] - q[1]['total_logp']:.2f}",
                     "times_likelier": two_figures(math.exp(q[8]["total_logp"] - q[1]["total_logp"])),
                     "caution": _beam_caution(q)}
        for r in beam["cost"]:
            base = next(b for b in beam["cost"] if b["context"] == r["context"] and b["width"] == 1)
            d["beam"][f"s{r['context']}_w{r['width']}"] = {
                "step": ms(r["step_ms"]), "reorder": ms(r["reorder_ms"]),
                "reorder_pct": pct(r["reorder_ms"] / r["step_ms"]),
                "both": ms(r["step_ms"] + r["reorder_ms"]),
                "slower": f"{(r['step_ms'] + r['reorder_ms']) / base['step_ms']:.1f}",
                "cache_mb": f"{r['cache_bytes'] / 2**20:,.0f}",
                "cache_x": f"{r['cache_bytes'] / base['cache_bytes']:.1f}",
                "own": f"{r['blocks_own']:,}", "shared": f"{r['blocks_shared']:,}",
                "saved": f"{r['blocks_own'] / r['blocks_shared']:.1f}"}
        steps = [s for s in con["fast"]["log"] if not s["token"].startswith("<|")]
        free_steps = [s for s in steps if s["allowed"] > 1]
        d["con"] = {
            "states": con["states"], "compile_s": f"{con['compile_s']:.1f}",
            "table_mb": f"{con['table_bytes'] / 2**20:.0f}", "samples": con["samples"],
            "free_parse": con["free"]["parse"], "free_match": con["free"]["match"],
            "held_parse": con["held"]["parse"], "held_match": con["held"]["match"],
            "step": ms(con["fast"]["step_ms"]), "slow": ms(con["slow"]["mask_ms"]),
            "slow_x": f"{con['slow']['mask_ms'] / con['fast']['step_ms']:.1f}",
            "fast": ms(con["fast"]["mask_ms"]),
            "fast_pct": pct(con["fast"]["mask_ms"] / con["fast"]["step_ms"]),
            "speedup": two_figures(con["slow"]["mask_ms"] / con["fast"]["mask_ms"]),
            "batch_step": ms(con["held"]["step_ms"]), "batch_mask": ms(con["held"]["mask_ms"]),
            "batch_pct": pct(con["held"]["mask_ms"] / con["held"]["step_ms"]),
            "narrow": con["narrow_steps"], "content_steps": con["content_steps"],
            "free_steps": len(free_steps),
            "min_legal_pct": pct(min(s["legal_mass"] for s in steps)),
            "first_legal_pct": pct(steps[0]["legal_mass"]),
            "poem_text": con["poem"]["texts"][0],
            "poem_legal": ("less than a millionth of" if con["poem"]["log"][0]["legal_mass"] < 1e-6
                           else pct(con["poem"]["log"][0]["legal_mass"]) + "% of"),
            "total_x": f"{1 + con['slow']['mask_ms'] / con['fast']['step_ms']:.1f}",
            "free_fenced": sum(t.lstrip().startswith("```") for t in con["free"]["texts"]),
            "free_lines": sum("\n" in t and not t.lstrip().startswith("```")
                              for t in con["free"]["texts"]),
            "answer": con["fast"]["texts"][0]}
        if m == MAIN:
            _check_prose(m, {"gen": gen, "cost": cost, "beam": beam, "con": con})
        v[m] = d
    w = {f"t{str(T).replace('.', '_')}": {k: f"{p * 100:.0f}" for k, p in zip("abcd", softmax(WORKED, T), strict=True)}
         for T in (0.5, 1.0, 2.0)}
    return {"c16": {**v[MAIN], "a100": v[OTHER], "worked": w}}
