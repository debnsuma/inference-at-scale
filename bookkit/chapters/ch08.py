"""Chapter 8, speculative decoding: figures, the round animation, code panels and numbers."""

from __future__ import annotations

from bookkit import charts
from bookkit.svg import ROW, UNIT, Fig

CH = "08-speculative-decoding"
BEST, WORST = "copy", "story"  # the prompt kinds the two-line charts show
PROMPT_NAMES = {"copy": "Copy a paragraph", "code": "Write code",
                "explain": "Explain", "story": "Write a story"}


def _rows(sweep: dict) -> dict:
    return {(r["prompt"], r["k"]): r for r in sweep["rows"]}


def _label(token: str) -> str:
    """A token as it is shown on a chip."""
    text = token.strip().replace("\n", " ") or "\u21b5"
    return text if len(text) <= 10 else text[:9] + "\u2026"


def _pick_round(trace: list[dict]) -> int:
    """The round the figures show: some guesses kept, some thrown away, plain words only."""
    def plain(r):
        return all(t.strip().isalpha() for t in r["proposed"] + r["target"])
    k = len(trace[0]["proposed"])
    for want in (lambda r: 1 <= r["accepted"] <= k - 2 and plain(r),
                 lambda r: 1 <= r["accepted"] < k and plain(r), lambda r: r["accepted"] < k):
        for i, r in enumerate(trace[1:], start=1):
            if want(r):
                return i
    raise SystemExit("chapter 8: no round with a rejected guess to draw")


def _written_before(trace: list[dict], i: int) -> list[str]:
    out: list[str] = []
    for r in trace[:i]:
        out += r["proposed"][:r["accepted"]] + [r["target"][r["accepted"]]]
    return out


def tall_flow(label: str, steps: list[tuple[str, str]], gap: int = 92) -> Fig:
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


# One round, drawn as a function of the step, so nothing moves between frames.
COL, CHIP_W, CHIP_H = 98, 92, 30


def _chip(f: Fig, col: int, y: float, text: str, cls: str = "f-chip") -> None:
    x = 20 + col * COL
    f.rect(x, y, CHIP_W, CHIP_H, cls)
    f.text(x + CHIP_W / 2, y + 20, _label(text), "f-lbl small mute" if "ghost" in cls
           else "f-lbl small", "middle")


def round_frame(g: dict, step: int) -> Fig:
    """Step 0: the text so far. 1 to k: the draft guesses. k+1: the target's pass.
    k+2: compare. k+3: keep and discard. k+4: both caches rolled back."""
    trace = g["trace"]
    i = _pick_round(trace)
    r, k = trace[i], g["k"]
    n = r["accepted"]
    before = _written_before(trace, i)[-3:]
    verify, compare, keep, back = k + 1, k + 2, k + 3, k + 4
    f = Fig(20 + (k + 4) * COL + 14, 348, "One round of speculative decoding")
    y_text, y_draft, y_target, y_cache = 34, 112, 196, 286

    f.tag(20, 8, "text written so far")
    for c, t in enumerate(before):
        _chip(f, c, y_text, t)
    if step >= keep:  # the kept guesses and the target's own token join the text
        for j in range(n):
            _chip(f, 3 + j, y_text, r["proposed"][j], "f-chip hot")
        _chip(f, 3 + n, y_text, r["target"][n], "f-chip hot")

    f.tag(20, y_draft + 6, "draft")
    f.text(20, y_draft + 42, f"{k} small passes", "f-lbl small mute")
    for j in range(min(step, k)):
        cls = "f-chip hot" if step == j + 1 else "f-chip ghost" if step >= keep and j >= n \
            else "f-chip"
        _chip(f, 3 + j, y_draft, r["proposed"][j], cls)

    f.tag(20, y_target + 6, "target")
    f.text(20, y_target + 42, "1 large pass", "f-lbl small mute")
    if step >= verify:
        for j in range(k + 1):
            cls = "f-chip hot" if step == verify else "f-chip"
            if step >= keep:
                cls = "f-chip ghost" if j > n else "f-chip" if j < n or step > keep else "f-chip hot"
            _chip(f, 3 + j, y_target, r["target"][j], cls)
        f.text(20 + 3 * COL, y_target + CHIP_H + 18,
               "the target's own choice for each place", "f-lbl small mute")
    if step >= compare:  # judged left to right; nothing after the first miss counts
        for j in range(k):
            x = 20 + (3 + j) * COL + CHIP_W / 2
            mark = "=" if j < n else "\u2260" if j == n else "not judged"
            f.text(x, (y_draft + CHIP_H + y_target) / 2 + 6, mark,
                   "f-lbl small mute" if j > n else "f-lbl big", "middle")

    # The two caches: one cell per token. Tinted cells were there before the round.
    cell, old = 14, 12
    for row, (name, grown) in enumerate((("draft cache", min(step, k)),
                                         ("target cache", k + 1 if step >= verify else 0))):
        y = y_cache + row * 28
        f.text(20, y + 12, name, "f-lbl small")
        for c in range(old):
            f.rect(130 + c * cell, y, cell, cell, "f-cell cached")
        for c in range(grown):
            x = 130 + (old + c) * cell
            fresh = (row == 0 and step == c + 1) or (row == 1 and step == verify)
            if step >= back and c > n:
                f.rect(x + 2, y + 2, cell - 4, cell - 4, "f-chip ghost")
            else:
                f.rect(x, y, cell, cell, "f-cell hot" if fresh else "f-cell cached")
    f.text(130 + (old + k + 2) * cell + 8, y_cache + 12,
           "one cell per token the model has read", "f-lbl small mute")
    if step >= back:
        f.text(130 + (old + k + 2) * cell + 8, y_cache + 40,
               "dashed: rows dropped by the rollback", "f-lbl small mute")
    return f


def round_captions(g: dict) -> list[str]:
    trace = g["trace"]
    r, k = trace[_pick_round(trace)], g["k"]
    n = r["accepted"]
    kept = "guess" if n == 1 else "guesses"
    caps = ["The text so far. Both models hold a cache of it, and the newest token is the next input."]
    caps += [f"The draft makes guess {j + 1} with one small pass"
             + (", fed by its own previous guess." if j else ".") for j in range(k)]
    caps += [f"The target reads the newest token and all {k} guesses in one pass, "
             f"and writes its own choice for each place.",
             f"Compare from the left: {n} {kept} match{'es' if n == 1 else ''}, then the target disagrees.",
             f"Keep the {n} matching {kept} and the target's own token. Everything after is discarded.",
             f"Both caches drop the rows of the discarded guesses. This round wrote {n + 1} tokens "
             f"with one target pass."]
    return caps


def _cache_column(f: Fig, x: float, y: float, name: str, kept: int, hot: int = 0, gone: int = 0):
    """A K tensor of one head: `kept` cached rows, then `hot` new rows, then `gone` dropped rows."""
    w, rows = UNIT["d"], kept + hot
    for r in range(rows):
        f.rect(x, y + r * ROW, w, ROW, "f-cell hot" if r >= kept else "f-cell cached")
    for c in range(1, 8):
        f.line(x + c * w / 8, y, x + c * w / 8, y + rows * ROW, "f-gridline")
    h = rows * ROW
    for x1, y1, x2, y2, dim in ((x, y, x + w, y, "d"), (x, y + h, x + w, y + h, "d"),
                                (x, y, x, y + h, "S"), (x + w, y, x + w, y + h, "S")):
        f.line(x1, y1, x2, y2, f"f-edge e{dim}")
    for r in range(gone):
        f.rect(x + 2, y + h + 4 + r * ROW, w - 4, ROW - 3, "f-chip ghost")
    f.text(x - 9, y + h / 2 + 5, "S", "f-dim dS", "end")
    f.text(x + w / 2, y + (rows + gone) * ROW + 22, "d", "f-dim dd", "middle")
    f.tag(x + w / 2, y - 26, name, "middle")


def rollback_figure(g: dict) -> Fig:
    """The target's keys for one head: before the round, after its pass, after the rollback."""
    trace = g["trace"]
    r, k = trace[_pick_round(trace)], g["k"]
    n, base = r["accepted"], 6
    f = Fig(720, 268, "Rolling a KV cache back after a rejected guess")
    y = 50
    _cache_column(f, 60, y, "K before the round", base)
    _cache_column(f, 300, y, "K after the pass", base, hot=k + 1)
    _cache_column(f, 540, y, "K after the rollback", base + n + 1, gone=k - n)
    f.wire([(60 + 108, y + 36), (300 - 24, y + 36)])
    f.text((168 + 276) / 2, y + 28, f"+ {k + 1} rows", "f-lbl small", "middle")
    f.wire([(300 + 108, y + 36), (540 - 24, y + 36)])
    f.text((408 + 516) / 2, y + 28, f"keep {n + 1}", "f-lbl small", "middle")
    f.text(60, 252, f"The pass added a row for the newest token and for each of the {k} guesses. "
           f"{n} guess{'' if n == 1 else 'es'} survived, so {k - n} rows go.", "f-lbl small mute")
    return f


def residual_figure(s: dict) -> Fig:
    """Target p against draft q, token by token: the overlap, the excess and the shortfall."""
    p = s["p"]
    q = s["cases"]["poor"]["q"]
    scale, bw, pitch, x0, base = 300, 58, 104, 70, 190
    f = Fig(x0 + len(p) * pitch + 10, 286, "Where the draft offers too much and too little")
    f.line(x0 - 20, base, x0 + len(p) * pitch - 20, base, "f-axis")
    for i, (pi, qi) in enumerate(zip(p, q, strict=True)):
        x = x0 + i * pitch
        low, high = min(pi, qi), max(pi, qi)
        f.rect(x, base - low * scale, bw, low * scale, "f-cell cached")
        f.rect(x, base - high * scale, bw, (high - low) * scale,
               "f-cell hot" if pi > qi else "f-cell waste")
        f.rect(x, base - high * scale, bw, high * scale, "f-chip ghost")
        f.text(x + bw / 2, base - high * scale - 22, f"p {pi:.2f}", "f-tick strong", "middle")
        f.text(x + bw / 2, base - high * scale - 8, f"q {qi:.2f}", "f-tick", "middle")
        f.text(x + bw / 2, base + 18, f"token {i}", "f-tick", "middle")
    y = base + 48
    f.swatch(x0 - 20, y, "f-cell cached", "min(p, q): guesses that are kept")
    f.swatch(x0 + 270, y, "f-cell waste", "q above p: guesses that are rejected")
    f.swatch(x0 - 20, y + 26, "f-cell hot", "p above q: what the resampling must add back")
    return f


def tree_figure() -> Fig:
    """A tree of candidates flattened into one pass, and the mask that keeps branches apart."""
    f = Fig(740, 262, "A tree of candidate tokens verified in one pass")
    nodes = [("from", None, 20, 110), ("the", 0, 150, 62), ("its", 0, 150, 158),
             ("food", 1, 280, 30), ("interior", 1, 280, 94), ("contents", 2, 280, 158)]
    w, h = 96, 30
    for i, (word, parent, x, y) in enumerate(nodes):
        if parent is not None:
            px, py = nodes[parent][2] + w, nodes[parent][3] + h / 2
            f.wire([(px, py), (px + 14, py), (px + 14, y + h / 2), (x - 1, y + h / 2)])
        f.rect(x, y, w, h, "f-chip" if i else "f-chip hot")
        f.text(x + w / 2 + 8, y + 20, word, "f-lbl small", "middle")
        f.badge(x + 14, y + h / 2, i)
    f.text(20, 226, "newest token, then two guesses for the next place,", "f-lbl small mute")
    f.text(20, 244, "each with its own continuations", "f-lbl small mute")
    x0, y0, c = 500, 50, 28
    for r in range(6):
        seen, j = {r}, r
        while nodes[j][1] is not None:  # walk up to the root
            j = nodes[j][1]
            seen.add(j)
        for col in range(6):
            f.rect(x0 + col * c, y0 + r * c, c, c, "f-cell cached" if col in seen else "f-cell mask")
        f.text(x0 - 10, y0 + r * c + 19, f"{r}  {nodes[r][0]}", "f-tick strong", "end")
        f.text(x0 + r * c + c / 2, y0 - 8, r, "f-tick strong", "middle")
    f.swatch(x0 - 60, 244, "f-cell cached", "may look at")
    f.swatch(x0 + 70, 244, "f-cell mask", "hidden")
    return f


def _legend(f: Fig, names: list[tuple[str, str]], where: str = "top") -> Fig:
    """Name the lines of a chart in a corner that the lines leave free."""
    y = 52 if where == "top" else 222
    for i, (name, cls) in enumerate(names):
        yy = y + i * 20
        f.o.append(f'<polyline points="86,{yy} 114,{yy}" class="f-series {cls}"/>')
        f.o.append(f'<circle cx="100" cy="{yy}" r="4" class="f-dot {cls}"/>')
        f.text(122, yy + 4, name, "f-tick strong")
    return f


def speedup_chart(sweep: dict) -> Fig:
    rows = _rows(sweep)
    ks = sweep["ks"]
    series = [(PROMPT_NAMES[BEST].lower(), [rows[BEST, k]["speedup"] for k in ks], "b"),
              (PROMPT_NAMES[WORST].lower(), [rows[WORST, k]["speedup"] for k in ks], "a")]
    f = charts.line_chart("Measured speed-up against the number of guesses per round",
                          [str(k) for k in ks], series, "speed-up over the target alone",
                          "guesses per round", end_labels=False)
    _legend(f, [(n, c) for n, _, c in series], "top")
    ymax = charts.nice_max(max(max(v) for _, v, _ in series))
    y = 264 - (264 - 34) / ymax  # the height of 1.0: the frame is 600 by 320
    f.line(66, y, 576, y, "f-axis")
    f.text(74, y + 15, "1.0: no gain", "f-tick strong")
    return f


def figures(result) -> dict:
    cost = result("spark", CH, "01_verify_cost")
    g = result("spark", CH, "02_greedy_speculative")
    sweep = result("spark", CH, "04_speedup_sweep")
    rows = _rows(sweep)
    ks, mid = sweep["ks"], 4
    busy = f"{cost['busy_batch']} conversations in the batch"
    return {
        "c08_pass_cost": _legend(charts.line_chart(
            "Time of one pass of the target over several new tokens",
            [str(n) for n in cost["new_tokens"]],
            [(busy, cost["busy_ms"], "a"), ("one conversation", cost["target_ms"], "b")],
            "ms for the whole pass", "new tokens per conversation in the pass",
            end_labels=False), [(busy, "a"), ("one conversation", "b")]),
        "c08_round_flow": tall_flow("One round of speculative decoding", [
            ("Draft guesses k tokens", "k small passes, one after another"),
            ("Target checks them", "one pass over k + 1 tokens"),
            ("Keep the matching run", "stop at the first wrong guess"),
            ("Commit", "kept guesses + 1 target token"),
            ("Roll back both caches", "forget the discarded guesses")], gap=200),
        "c08_rollback": rollback_figure(g),
        "c08_residual": residual_figure(result("spark", CH, "03_sampling_exact")),
        "c08_expected": _legend(charts.line_chart(
            "Expected tokens per round from the formula",
            [str(k) for k in (1, 2, 4, 8, 16)],
            [("9 in 10 guesses kept", [sum(0.9 ** i for i in range(k + 1)) for k in (1, 2, 4, 8, 16)], "b"),
             ("6 in 10 guesses kept", [sum(0.6 ** i for i in range(k + 1)) for k in (1, 2, 4, 8, 16)], "a")],
            "expected tokens per round", "guesses per round", end_labels=False),
            [("9 in 10 guesses kept", "b"), ("6 in 10 guesses kept", "a")]),
        "c08_acceptance": charts.bar_chart(
            f"Share of the draft's guesses the target kept, {mid} guesses per round",
            [PROMPT_NAMES[p] for p in sweep["prompts"]],
            [100 * rows[p, mid]["alpha"] for p in sweep["prompts"]],
            "% kept", "kind of prompt"),
        "c08_speedup": speedup_chart(sweep),
        "c08_tree": tree_figure(),
        "c08_formula": _legend(charts.line_chart(
            "Speed-up predicted by the formula and measured",
            [str(k) for k in ks],
            [("formula", [rows["explain", k]["formula_speedup"] for k in ks], "a"),
             ("measured", [rows["explain", k]["speedup"] for k in ks], "b")],
            "speed-up over the target alone", "guesses per round", end_labels=False),
            [("formula", "a"), ("measured", "b")], "bottom"),
    }


def animations(result) -> dict:
    g = result("spark", CH, "02_greedy_speculative")
    caps = round_captions(g)
    return {"c08_round": [(round_frame(g, s), caps[s]) for s in range(len(caps))]}


# The end marker must be a line of the first loop only: the search for it runs from the bottom
# of the file, and the lookup loop further down has lines that look much the same.
_LOOP = ("while tokens.shape[1] < goal", "rollback(d_cache, d_len)")
PANELS = {
    "c08_round": ("c08_round_flow", "code/08-speculative-decoding/spec.py", _LOOP,
                  {1: ["# Draft:", "# its own guess", "# what it has not read", "guess = tokens",
                       "proposal = []", "for _ in range(k)", "out = draft(", "guess = out.logits",
                       "proposal.append", "proposal = torch.cat"],
                   2: ["# Target:", "# newest token and all", "inputs = torch.cat", "out = target(",
                       "choice = out.logits"],
                   3: ["# Keep guesses", "# one the target disagrees", "agree =", "n = int("],
                   4: ["# Commit", "# one token from the target", "# its correction",
                       "# after the last guess", "own = choice", "tokens = torch.cat"],
                   5: ["# Roll back", "# of the discarded", "rollback(", "d_len ="]}, "code-wide"),
}
LISTINGS = {
    "c08_lookup_guess": ("code/08-speculative-decoding/spec.py", "lookup_guess"),
    "c08_rollback": ("code/08-speculative-decoding/spec.py", "rollback"),
    "c08_token": ("code/08-speculative-decoding/spec.py", "speculative_token"),
    "c08_expected": ("code/08-speculative-decoding/spec.py",
                     ("def expected_tokens", "return sum(alpha ** i")),
    "c08_speedup_fn": ("code/08-speculative-decoding/spec.py", "expected_speedup"),
}
OUTPUTS = {
    "c08_verify_cost": ("spark", CH, "01_verify_cost"),
    "c08_greedy": ("spark", CH, "02_greedy_speculative"),
    "c08_greedy_a100": ("a100", CH, "02_greedy_speculative",
                        ("target passes:", "in 32-bit numbers")),
    "c08_sampling": ("spark", CH, "03_sampling_exact"),
    "c08_sweep": ("spark", CH, "04_speedup_sweep"),
    "c08_lookup": ("spark", CH, "05_prompt_lookup"),
    "c08_busy": ("spark", CH, "06_busy_pass"),
}


def _ms(v: float) -> str:
    return f"{v:.0f}" if v >= 100 else f"{v:.1f}"


def _machine(result, m: str) -> dict:
    cost = result(m, CH, "01_verify_cost")
    g = result(m, CH, "02_greedy_speculative")
    sweep = result(m, CH, "04_speedup_sweep")
    rows = _rows(sweep)
    t = dict(zip(cost["new_tokens"], cost["target_ms"], strict=True))
    b = dict(zip(cost["new_tokens"], cost["busy_ms"], strict=True))
    d = dict(zip(cost["new_tokens"], cost["draft_ms"], strict=True))
    proposed = g["k"] * g["rounds"]
    best = max(sweep["rows"], key=lambda r: r["speedup"])
    worst = min(sweep["rows"], key=lambda r: r["speedup"])
    identical = sum(r["same_tokens"] == sweep["new_tokens"] for r in sweep["rows"])
    return {
        "pass1": _ms(t[1]), "pass16": _ms(t[16]), "pass16_ratio": f"{t[16] / t[1]:.2f}",
        "busy1": _ms(b[1]), "busy16": _ms(b[16]), "busy16_ratio": f"{b[16] / b[1]:.1f}",
        "draft1": _ms(d[1]), "cost_ratio": f"{cost['cost_ratio']:.2f}",
        "target_gb": f"{cost['target_weights_bytes'] / 2**30:.1f}",
        "draft_gb": f"{cost['draft_weights_bytes'] / 2**30:.1f}",
        "g": {"rounds": g["rounds"], "tpp": f"{(g['kept'] + g['rounds']) / g['rounds']:.2f}",
              "kept": g["kept"], "proposed": proposed, "wasted": proposed - g["kept"],
              "alone_ms": f"{g['alone_ms']:,.0f}", "spec_ms": f"{g['spec_ms']:,.0f}",
              "speedup": f"{g['alone_ms'] / g['spec_ms']:.2f}", "same": g["same_tokens"],
              "same32": g["same_tokens_32"],
              "draft_share": f"{100 * g['draft_ms'] / g['spec_ms']:.0f}"},
        "sw": {p: {f"k{k}": {"kept": f"{100 * rows[p, k]['alpha']:.0f}",
                             "tpp": f"{rows[p, k]['tokens_per_pass']:.2f}",
                             "speedup": f"{rows[p, k]['speedup']:.2f}",
                             "f_speedup": f"{rows[p, k]['formula_speedup']:.2f}",
                             "wasted": f"{100 * rows[p, k]['wasted']:.0f}",
                             "same": rows[p, k]["same_tokens"]}
                   for k in sweep["ks"]} for p in sweep["prompts"]},
        "best": {"prompt": best["prompt"], "k": best["k"], "speedup": f"{best['speedup']:.2f}"},
        "worst": {"prompt": worst["prompt"], "k": worst["k"], "speedup": f"{worst['speedup']:.2f}",
                  "slowdown": f"{1 / worst['speedup']:.1f}"},
        "lu": {r["prompt"]: {"rounds": r["rounds"], "matched": r["matched_rounds"],
                             "kept": r["kept"], "tpp": f"{r['tokens_per_pass']:.2f}",
                             "speedup": f"{r['speedup']:.2f}",
                             "draft_speedup": f"{r['draft_speedup']:.2f}"}
               for r in result(m, CH, "05_prompt_lookup")["rows"]},
        "busy2": _ms(b[2]), "busy_step_pct": f"{100 * (b[2] - b[1]) / (b[16] - b[1]):.0f}",
        "bp": {f"n{r['new_tokens']}": {"mm": _ms(r["matrix multiplications"]),
                                         "att": _ms(r["attention"]), "copy": _ms(r["copying"]),
                                         "total": _ms(r["total_ms"])}
               for r in result(m, CH, "06_busy_pass")["rows"]},
        "paying": sum(r["speedup"] > 1 for r in sweep["rows"]), "runs": len(sweep["rows"]),
        "identical": identical, "differing": len(sweep["rows"]) - identical,
    }


def _check_claims(v: dict, result) -> None:
    """Sentences in the chapter lean on these facts. If a rerun breaks one, stop the build so
    the sentence is rewritten instead of left false."""
    cost_s, cost_a = result("spark", CH, "01_verify_cost"), result("a100", CH, "01_verify_cost")
    sw_s = _rows(result("spark", CH, "04_speedup_sweep"))
    sw_a = _rows(result("a100", CH, "04_speedup_sweep"))
    ks = result("spark", CH, "04_speedup_sweep")["ks"]
    ga = result("a100", CH, "02_greedy_speculative")
    gs = result("spark", CH, "02_greedy_speculative")
    t = dict(zip(cost_s["new_tokens"], cost_s["target_ms"], strict=True))
    b = dict(zip(cost_s["new_tokens"], cost_s["busy_ms"], strict=True))
    lu = {m: {r["prompt"]: r for r in result(m, CH, "05_prompt_lookup")["rows"]}
          for m in ("spark", "a100")}
    bp = {m: {r["new_tokens"]: r for r in result(m, CH, "06_busy_pass")["rows"]}
          for m in ("spark", "a100")}
    facts = {
        "a 16-token pass costs within 25% of a 1-token pass on both machines":
            all(0.75 < c["target_ms"][4] / c["target_ms"][0] < 1.25 for c in (cost_s, cost_a)),
        "under a batch of 16 a 16-token pass costs about twice a 1-token pass":
            1.6 < b[16] / b[1] < 2.8 and t[16] / t[1] < 1.25,
        "the draft costs under a third of the target on the Spark": cost_s["cost_ratio"] < 0.34,
        "the draft costs over two thirds of the target on the A100": cost_a["cost_ratio"] > 0.66,
        "32-bit runs are identical on both machines":
            gs["same_tokens_32"] == gs["new_tokens"] and ga["same_tokens_32"] == ga["new_tokens"],
        "the Spark's 16-bit run of script 02 is identical": gs["same_tokens"] == gs["new_tokens"],
        "the A100's 16-bit run of script 02 parts company": ga["tie"] is not None,
        "the A100 tie gap is under 2 steps of 16-bit precision":
            ga["tie"] is not None and ga["tie"]["gap"] < 2 * ga["tie"]["step"],
        "script 02 is faster with the draft on the Spark and slower on the A100":
            gs["alone_ms"] / gs["spec_ms"] > 1.2 and ga["alone_ms"] / ga["spec_ms"] < 0.9,
        "acceptance falls from copy to code to explain to story at 4 guesses":
            sw_s["copy", 4]["alpha"] > sw_s["code", 4]["alpha"] > sw_s["explain", 4]["alpha"]
            > sw_s["story", 4]["alpha"],
        "copy speeds up with every extra guess on the Spark":
            all(sw_s["copy", a]["speedup"] < sw_s["copy", b]["speedup"]
                for a, b in zip(ks, ks[1:], strict=False)),
        "the story is best at 1 or 2 guesses and slower than alone at 8 and 16":
            max(ks, key=lambda k: sw_s["story", k]["speedup"]) <= 2
            and sw_s["story", 8]["speedup"] < 1 and sw_s["story", 16]["speedup"] < 1,
        "the formula is within 5% of the measured speed-up in 3 runs of 4, and within 20% in all":
            all(abs(r["formula_speedup"] / r["speedup"] - 1) < 0.20
                for rows in (sw_s, sw_a) for r in rows.values())
            and sum(abs(r["formula_speedup"] / r["speedup"] - 1) < 0.05
                    for r in sw_s.values()) >= 0.75 * len(sw_s),
        "the first rounds of script 02 show both a full acceptance and a round that keeps nothing":
            {0, gs["k"]} <= {r["accepted"] for r in gs["trace"][:6]},
        "on the A100 only the copy prompt gains, and by under 1.5x":
            all(r["speedup"] < 1.02 for (p, _), r in sw_a.items() if p != "copy")
            and max(r["speedup"] for r in sw_a.values()) < 1.5,
        "on the A100 a batch of 16 verifies 16 tokens for under 1.5 times a 1-token pass":
            cost_a["busy_ms"][4] / cost_a["busy_ms"][0] < 1.5,
        "lookup: edit and summarise gain over 1.25x on both machines, the story stays within 5% of 1":
            all(lu[m]["edit"]["speedup"] > 1.25 and lu[m]["summarise"]["speedup"] > 1.25
                and 0.95 < lu[m]["story"]["speedup"] < 1.05 for m in lu),
        "lookup: the draft model beats lookup on the Spark edit and summarise prompts":
            all(lu["spark"][p]["draft_speedup"] > lu["spark"][p]["speedup"]
                for p in ("edit", "summarise")),
        "lookup: on the A100 the draft model loses on every prompt, and on the Spark story too":
            all(r["draft_speedup"] < 1 for r in lu["a100"].values())
            and lu["spark"]["story"]["draft_speedup"] < 1,
        "lookup: the edit needs between 55% and 75% of the passes":
            0.55 < lu["spark"]["edit"]["rounds"] / result("spark", CH, "05_prompt_lookup")["new_tokens"] < 0.75,
        "the busy pass: from 1 to 2 tokens matrix multiplications stay within 15% while attention "
        "and copying each grow, and from 2 to 16 tokens matrix multiplications grow by over 15%":
            all(abs(bp[m][2]["matrix multiplications"] / bp[m][1]["matrix multiplications"] - 1) < 0.15
                and bp[m][2]["attention"] > 1.5 * bp[m][1]["attention"]
                and bp[m][2]["copying"] > 1.2 * bp[m][1]["copying"]
                and bp[m][16]["matrix multiplications"] > 1.15 * bp[m][2]["matrix multiplications"]
                for m in bp),
        "the draft's cache per token is over half the target's":
            cost_s["draft_cache_bytes_per_token"] > 0.5 * cost_s["target_cache_bytes_per_token"],
    }
    broken = [name for name, ok in facts.items() if not ok]
    if broken:
        raise SystemExit("chapter 8 says things the results no longer support: " + "; ".join(broken))


def variables(result) -> dict:
    cost = result("spark", CH, "01_verify_cost")
    g = result("spark", CH, "02_greedy_speculative")
    samp = result("spark", CH, "03_sampling_exact")
    sweep = result("spark", CH, "04_speedup_sweep")
    trace = g["trace"]
    shown = trace[_pick_round(trace)]
    tie = result("a100", CH, "02_greedy_speculative")["tie"] or {}
    close, poor = samp["cases"]["close"], samp["cases"]["poor"]
    gap = max(abs(f - v) for c in (close, poor) for f, v in zip(c["freq"], samp["p"], strict=True))
    v = {
        "target": cost["target"], "draft": cost["draft"], "k": g["k"], "new_tokens": g["new_tokens"],
        "context": cost["context"], "busy_batch": cost["busy_batch"],
        "sweep_tokens": sweep["new_tokens"],
        "lu_k": result("spark", CH, "05_prompt_lookup")["k"],
        "lu_ngram": result("spark", CH, "05_prompt_lookup")["ngram"],
        "lu_tokens": result("spark", CH, "05_prompt_lookup")["new_tokens"],
        "target_layers": cost["target_layers"], "draft_layers": cost["draft_layers"],
        "target_params": f"{cost['target_params'] / 1e9:.1f}",
        "draft_params": f"{cost['draft_params'] / 1e9:.1f}",
        "param_ratio": f"{cost['target_params'] / cost['draft_params']:.0f}",
        "layer_ratio": f"{cost['draft_layers'] / cost['target_layers']:.2f}",
        "target_cache_kb": f"{cost['target_cache_bytes_per_token'] / 1024:.0f}",
        "draft_cache_kb": f"{cost['draft_cache_bytes_per_token'] / 1024:.0f}",
        "cache_extra_pct": f"{100 * cost['draft_cache_bytes_per_token'] / cost['target_cache_bytes_per_token']:.0f}",
        "weights_extra_pct": f"{100 * cost['draft_weights_bytes'] / cost['target_weights_bytes']:.0f}",
        "shown": {"kept": shown["accepted"], "dropped": g["k"] - shown["accepted"],
                  "written": shown["accepted"] + 1,
                  "wrong": _label(shown["proposed"][shown["accepted"]]),
                  "right": _label(shown["target"][shown["accepted"]]),
                  "first": _label(shown["proposed"][0])},
        "tie": {"position": tie.get("position", ""), "gap": f"{tie.get('gap', 0):.2f}",
                "step": f"{tie.get('step', 0):g}"},
        "samp": {"draws": f"{samp['draws']:,}",
                 "close_accept": f"{100 * close['accept_rate']:.1f}",
                 "close_overlap": f"{100 * close['overlap']:.0f}",
                 "poor_accept": f"{100 * poor['accept_rate']:.1f}",
                 "poor_overlap": f"{100 * poor['overlap']:.0f}",
                 "gap": f"{gap:.3f}",
                 "shortcut_first": f"{samp['shortcut_freq'][0]:.2f}",
                 "p_first": f"{samp['p'][0]:.2f}",
                 "seq_runs": f"{samp['sequence_runs']:,}", "seq_gap": f"{samp['sequence_gap']:.4f}",
                 "seq_outcomes": 27},
        "spark": _machine(result, "spark"), "a100": _machine(result, "a100"),
    }
    _check_claims(v, result)
    return {"c08": v}
