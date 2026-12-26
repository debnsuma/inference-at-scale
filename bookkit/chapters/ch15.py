"""Chapter 15, forgetting tokens: figures, the animation, code panels, outputs and numbers."""

from __future__ import annotations

from bookkit import charts
from bookkit.figures import flow
from bookkit.svg import Fig

CH = "15-forgetting-tokens"
RULES = ["window", "first tokens + window", "heavy hitters + recent"]
KEYS = {"window": "window", "first tokens + window": "first", "heavy hitters + recent": "heavy"}


def pct(v: float) -> str:
    return f"{100 * v:.0f}"


def ppl(v: float) -> str:
    return f"{v:,.0f}" if v >= 100 else f"{v:.1f}"


def mb(v: float) -> str:
    return f"{v / 2**20:,.0f}" if v >= 10 * 2**20 else f"{v / 2**20:.1f}"


# ---------------------------------------------------------------- figures

def c15_formula(cost: dict) -> Fig:
    """The memory formula of chapter 2 with the one factor this chapter changes picked out."""
    parts = [("2", None, "K and V"), (str(cost["layers"]), "L", "layers"),
             (str(cost["kv_heads"]), "H", "KV heads"), (str(cost["head_dim"]), "d", "values per head"),
             ("S", "S", "tokens kept"), ("2", None, "bytes per value")]
    bw, gap, x0 = 96, 24, 14
    f = Fig(x0 * 2 + len(parts) * bw + (len(parts) - 1) * gap, 172, "The KV cache memory formula, "
            "with the number of tokens kept as the factor this chapter reduces")
    for i, (value, dim, caption) in enumerate(parts):
        x = x0 + i * (bw + gap)
        f.rect(x, 34, bw, 62, "f-chip hot" if dim == "S" else "f-box")
        if dim:
            for xa, ya, xb, yb in ((x, 34, x + bw, 34), (x, 96, x + bw, 96)):
                f.line(xa, ya, xb, yb, f"f-edge e{dim}")
            f.text(x + bw / 2, 24, "H_kv" if dim == "H" else dim, f"f-dim d{dim}", "middle")
        f.text(x + bw / 2, 73, value, "f-lbl big", "middle")
        f.text(x + bw / 2, 114, caption, "f-lbl small", "middle")
        if i < len(parts) - 1:
            f.text(x + bw + gap / 2, 72, "*", "f-lbl big", "middle")
    f.text(x0, 154, f"= {cost['bytes_per_row'] / 1024:.0f} KB for every token that is still "
           "remembered. Forget a token and its share comes back.", "f-lbl")
    return f


def c15_slice(r: dict) -> Fig:
    """Forgetting as a slice: the K of one layer before and after, drawn to scale."""
    f = Fig(660, 236, "Dropping the oldest rows of one layer's keys")
    f.tensor(70, 62, "d", "S", "K before", rows=8, cached=8)
    f.wire([(182, 110), (300, 110)])
    f.text(241, 100, "keep the newest rows", "f-lbl small", "middle")
    f.tensor(318, 62 + 6 * 12, "d", "S", "K after", rows=2, cached=2, name_pos="right")
    for row in range(6):
        f.rect(318, 62 + row * 12, 96, 12, "f-chip ghost")
    f.text(424, 100, "rows of forgotten tokens:", "f-lbl small mute")
    f.text(424, 118, "their memory is free again", "f-lbl small mute")
    f.text(70, 204, f"{r['rows_full']:,} rows become {r['rows_small']:,} in every layer. "
           "Each remaining row is unchanged.", "f-lbl small mute")
    f.text(70, 224, "It still carries the position its token had in the text.", "f-lbl small mute")
    return f


def _allowed(i: int, j: int, window: int | None, first: int) -> bool:
    return j <= i and (window is None or j > i - (window - first) or j < first)


def c15_tables() -> Fig:
    """Which token may look at which, for a full cache and for two capped ones."""
    n, cell = 10, 15
    grids = [("full cache", None, 0), ("window of 4", 4, 0), ("first 2 + window", 4, 2)]
    f = Fig(700, 268, "Who may look at whom under a full cache, a sliding window, and a window "
            "that keeps the first tokens")
    for g, (title, window, first) in enumerate(grids):
        x0, y0 = 62 + g * 216, 56
        f.tag(x0, y0 - 30, title)
        for i in range(n):
            for j in range(n):
                cls = ("f-cell mask" if j > i else
                       "f-cell cached" if _allowed(i, j, window, first) else "f-cell waste")
                f.rect(x0 + j * cell, y0 + i * cell, cell, cell, cls)
        f.rect(x0, y0, n * cell, n * cell, "f-chip ghost")
    f.text(52, 56 + 5 * 15 + 4, "row:", "f-lbl small mute", "end")
    f.text(52, 56 + 5 * 15 + 20, "asks", "f-lbl small mute", "end")
    f.text(62, 228, "column: the token being looked at", "f-lbl small mute")
    f.swatch(62, 256, "f-cell cached", "may look")
    f.swatch(170, 256, "f-cell waste", "forgotten")
    f.swatch(290, 256, "f-cell mask", "the future, never visible")
    return f


def c15_agreement(rows: list) -> Fig:
    f = charts.line_chart(
        "Share of next-token choices that match the full cache, by size of the sliding window",
        [f"{r['window']:,}" for r in rows],
        [("window alone", [100 * r["window_agreement"] for r in rows], "a"),
         ("first 4 tokens kept", [100 * r["first_agreement"] for r in rows], "b")],
        "% of next tokens that match the full cache", "rows in the cache", end_labels=False)
    for k, (name, cls) in enumerate((("window alone", "a"), ("first 4 tokens always kept", "b"))):
        y = 226 + k * 20
        f.o.append(f'<line x1="336" y1="{y}" x2="364" y2="{y}" class="f-series {cls}"/>')
        f.o.append(f'<circle cx="350" cy="{y}" r="4" class="f-dot {cls}"/>')
        f.text(372, y + 4, name, "f-tick strong")
    return f


def c15_rules(rows: list) -> Fig:
    """Agreement with the full cache for the three rules at each cache size."""
    budgets = sorted({r["budget"] for r in rows})
    f, (x0, x1, y0, y1) = charts._frame(
        "Agreement with the full cache for three eviction rules at three cache sizes",
        "% of next tokens that match the full cache", "rows in the cache, per layer", 100, h=346)
    styles = {"window": "f-bar ink", "first tokens + window": "f-box", "heavy hitters + recent": "f-bar"}
    slot = (x1 - x0) / len(budgets)
    bw = slot * 0.22
    for g, budget in enumerate(budgets):
        gx = x0 + g * slot + slot * 0.14
        for k, rule in enumerate(RULES):
            v = 100 * next(r["agreement"] for r in rows if r["budget"] == budget and r["rule"] == rule)
            bh = (y0 - y1) * v / 100
            bx = gx + k * (bw + 4)
            f.rect(bx, y0 - bh, bw, bh, styles[rule])
            f.text(bx + bw / 2, y0 - bh - 7, f"{v:.0f}", "f-tick strong", "middle")
        f.text(gx + (3 * bw + 8) / 2, y0 + 18, f"{budget}", "f-tick", "middle")
    f.h += 30
    for k, rule in enumerate(RULES):
        f.swatch(x0 + k * 176, f.h - 14, styles[rule], rule)
    return f


def c15_kept(r: dict, budget: int) -> Fig:
    """Where in the text the rows held at the end come from, for the window and for three layers."""
    n = r["tokens"]
    kept = r["kept"][str(budget)]
    lanes = [("window", list(range(n - budget, n)))]
    lanes += [(f"layer {i}", kept[i]) for i in (0, len(kept) // 2, len(kept) - 1)]
    x0, w, lane_h, gap = 92, 580, 22, 16
    f = Fig(700, 62 + len(lanes) * (lane_h + gap) + 34,
            "Positions in the text of the rows each layer still holds at the end")
    scale = w / n
    f.text(x0, 30, "start of the text", "f-lbl small mute")
    f.text(x0 + w, 30, "the newest token", "f-lbl small mute", "end")
    for k, (name, positions) in enumerate(lanes):
        y = 42 + k * (lane_h + gap)
        f.rect(x0, y, w, lane_h, "f-cell")
        for p in positions:
            f.rect(x0 + p * scale, y, max(scale, 1.4), lane_h, "f-bar ink")
        f.rect(x0, y, w, lane_h, "f-chip ghost")
        f.text(x0 - 10, y + 15, name, "f-lbl small", "end")
    yl = 42 + len(lanes) * (lane_h + gap) + 6
    f.line(x0, yl, x0 + w, yl, "f-axis")
    for t in range(0, n + 1, 256):
        f.line(x0 + t * scale, yl - 4, x0 + t * scale, yl + 4, "f-axis")
        f.text(x0 + t * scale, yl + 20, f"{t:,}", "f-tick", "middle")
    f.text(x0 + w, yl + 38, "position in the text", "f-tick", "end")
    f.h = yl + 46
    return f


def c15_need(need: list) -> Fig:
    """Rows needed to cover 90% of a token's attention, for each layer."""
    ymax = charts.nice_max(max(need))
    f, (x0, x1, y0, y1) = charts._frame(
        "Rows that hold 90% of a token's attention, layer by layer",
        "rows that hold 90% of the attention", "layer, from the first to the last", ymax)
    slot = (x1 - x0) / len(need)
    top = max(need)
    for i, v in enumerate(need):
        bh = (y0 - y1) * v / ymax
        f.rect(x0 + i * slot + slot * 0.15, y0 - bh, slot * 0.7, bh, "f-bar" if v == top else "f-bar ink")
        if i % 3 == 0 or i == len(need) - 1:
            f.text(x0 + i * slot + slot / 2, y0 + 18, i, "f-tick", "middle")
    return f


# ---------------------------------------------------------------- animation

A_TOKENS, A_BUDGET, A_FIRST, A_HEAVY = 14, 6, 2, (0, 5)


def _simulate(step: int) -> dict:
    """Rows held under each rule once token `step` has been written. Plain Python, the same
    ranking as code/15-forgetting-tokens/eviction.py."""
    held = {rule: [] for rule in RULES}
    score: dict = {}
    dropped = {rule: None for rule in RULES}
    for t in range(step + 1):
        for rule in RULES:
            rows = held[rule]
            dropped[rule] = None
            if len(rows) == A_BUDGET:
                if rule == "window":
                    victim = rows[0]
                elif rule == "first tokens + window":
                    victim = next(p for p in rows if p >= A_FIRST)
                else:
                    old = rows[:-(A_BUDGET // 2)]
                    victim = min(old, key=lambda p: (score[p], p))
                rows.remove(victim)
                dropped[rule] = victim
            rows.append(t)
        for p in range(t + 1):  # the new token looks hard at a few tokens and barely at the rest
            score[p] = score.get(p, 0) + (1.0 if p in A_HEAVY else 0.1)
    return {"held": held, "dropped": dropped}


def c15_frame(step: int) -> Fig:
    state = _simulate(step)
    cell, x0 = 34, 196
    f = Fig(700, 268, "A cache of six rows under three rules for what to forget")
    f.text(x0, 24, "position of each token in the text", "f-lbl small mute")
    for p in range(A_TOKENS):
        f.text(x0 + p * cell + cell / 2, 46, p, "f-tick", "middle")
    for k, rule in enumerate(RULES):
        y = 58 + k * 58
        f.text(x0 - 12, y + 16, rule, "f-lbl small", "end")
        f.text(x0 - 12, y + 32, f"holds {len(state['held'][rule])} rows", "f-lbl small mute", "end")
        for p in range(A_TOKENS):
            if p > step:
                cls = "f-chip ghost"
            elif p == step:
                cls = "f-cell hot"
            elif p in state["held"][rule]:
                cls = "f-cell cached"
            else:
                cls = "f-cell waste"
            f.rect(x0 + p * cell + 2, y, cell - 4, cell - 4, cls)
            if p == state["dropped"][rule]:
                f.line(x0 + p * cell + 6, y + 4, x0 + p * cell + cell - 8, y + cell - 8, "f-axis")
                f.line(x0 + p * cell + cell - 8, y + 4, x0 + p * cell + 6, y + cell - 8, "f-axis")
        if rule == RULES[2]:
            for p in A_HEAVY:
                f.o.append(f'<circle cx="{x0 + p * cell + cell / 2:g}" cy="{y + cell + 10:g}" r="3.5" class="f-badge"/>')
            f.text(x0 + (A_HEAVY[-1] + 1) * cell + 4, y + cell + 15,
                   "tokens that later tokens keep looking at", "f-lbl small mute")
    f.swatch(40, 252, "f-cell hot", "written now")
    f.swatch(170, 252, "f-cell cached", "row held in the cache")
    f.swatch(360, 252, "f-cell waste", "row forgotten")
    f.line(498, 241, 512, 255, "f-axis")
    f.line(512, 241, 498, 255, "f-axis")
    f.text(520, 253, "dropped on this step", "f-lbl small")
    return f


def _caption(step: int) -> str:
    state = _simulate(step)
    d = state["dropped"]
    if d["window"] is None:
        return (f"Token {step} is written. The cache has room for six rows and holds "
                f"{len(state['held']['window'])}, so nothing is forgotten yet.")
    return (f"Token {step} arrives and each cache must drop a row: the window drops token "
            f"{d['window']}, the second rule drops token {d['first tokens + window']}, "
            f"the third drops token {d['heavy hitters + recent']}.")


def clear_labels(f: Fig) -> Fig:
    """Give the value labels of a chart a white edge, so that a grid line behind one does not cut it."""
    edge = ' style="paint-order:stroke;stroke:var(--white);stroke-width:4px;stroke-linejoin:round"'
    f.o = [s.replace('class="f-tick strong"', 'class="f-tick strong"' + edge) for s in f.o]
    return f


# ---------------------------------------------------------------- what the build collects

def figures(result) -> dict:
    drop = result("spark", CH, "01_drop_rows")
    win = result("spark", CH, "02_sliding_window")
    rules = result("spark", CH, "03_eviction_rules")
    layers = result("spark", CH, "04_layers")
    cost = result("spark", CH, "05_cost")
    budget = min(r["budget"] for r in rules["rows"])
    return {
        "c15_formula": c15_formula(cost),
        "c15_slice": c15_slice(drop),
        "c15_tables": c15_tables(),
        "c15_agreement": clear_labels(c15_agreement(win["rows"])),
        "c15_rules": clear_labels(c15_rules(rules["rows"])),
        "c15_kept": c15_kept(rules, budget),
        "c15_need": c15_need(layers["need"]),
        "c15_cost": clear_labels(charts.line_chart(
            "Cache memory as the context grows, with every row kept and with a cap",
            [f"{r['context']:,}" for r in cost["rows"]],
            [("every row kept", [r["full_bytes"] / 2**20 for r in cost["rows"]], "a"),
             (f"newest {cost['budget']:,} rows kept", [r["capped_bytes"] / 2**20 for r in cost["rows"]], "b")],
            "MB of cache for one conversation", "tokens in the conversation", unit="MB")),
        "c15_loop": flow("One decode step with a cache that is full", [
            ("Rank the stored rows", "one priority per row, per layer"),
            ("Drop the lowest", "from K and V, in that layer"),
            ("Decode one token", "at its true position in the text"),
            ("Update the scores", "add the attention it just paid")], loop=(1, 4)),
    }


def animations(result) -> dict:
    return {"c15_cache": [(c15_frame(s), _caption(s)) for s in range(4, 12)]}


PANELS = {
    "c15_loop": ("c15_loop", "code/15-forgetting-tokens/03_eviction_rules.py",
                 ("for t in range(budget, N - 1):", "        dim=1)"),
                 {1: ["priority = torch.stack", "priorities(rule", "score[i][b], half)",
                      "for b, rule in enumerate"],
                  2: ["keep = all_but_lowest", "keep_rows(layer, keep)", "pos[i] = pos[i].gather",
                      "score[i] = score[i].gather"],
                  3: ["where = torch.full", "device=device)", "out = model(batch", "cache=cache,",
                      "position_ids=where", "use_cache=True,", "output_attentions=True)"],
                  4: ["paid = a.float()", "score[i] = F.pad", "score[i] = score[i] + paid",
                      "pos[i] = torch.cat", "dim=1)"]}, "code-wide"),
}

LISTINGS = {
    "c15_predict": ("code/15-forgetting-tokens/01_drop_rows.py", "predict"),
    "c15_window_table": ("code/15-forgetting-tokens/eviction.py", "window_table"),
    "c15_sweep": ("code/15-forgetting-tokens/02_sliding_window.py",
                  ("rows = [{", 'row[name + "_perplexity"]')),
    "c15_priorities": ("code/15-forgetting-tokens/eviction.py", "priorities"),
    "c15_keep_rows": ("code/15-forgetting-tokens/eviction.py", "keep_rows"),
    "c15_all_but_lowest": ("code/15-forgetting-tokens/eviction.py", "all_but_lowest"),
    "c15_need": ("code/15-forgetting-tokens/04_layers.py",
                 ("for a in out.attentions:", "need.append")),
}

OUTPUTS = {
    "c15_drop": ("spark", CH, "01_drop_rows"),
    "c15_window": ("spark", CH, "02_sliding_window", ("document:", "1024 rows")),
    "c15_openings": ("spark", CH, "02_sliding_window", ("a cache of", "16 kept")),
    "c15_rules": ("spark", CH, "03_eviction_rules"),
    "c15_sink": ("spark", CH, "04_layers", ("share of attention", "first token, layers 14 to")),
    "c15_need": ("spark", CH, "04_layers", ("rows that hold 90%", "rows needed, layers 14 to")),
    "c15_plans": ("spark", CH, "04_layers", ("same for every layer", "rows in layers 0, 9")),
    "c15_cost": ("spark", CH, "05_cost"),
}


def variables(result) -> dict:
    drop = result("spark", CH, "01_drop_rows")
    win = result("spark", CH, "02_sliding_window")
    rules = result("spark", CH, "03_eviction_rules")
    layers = result("spark", CH, "04_layers")
    v: dict = {
        "tokens": f"{win['tokens']:,}", "scored": win["scored"], "first": win["first"],
        "full_ppl": ppl(win["full_perplexity"]),
        "drop": {"prefill": f"{drop['prefill']:,}", "window": drop["window"], "steps": drop["steps"],
                 "rows_full": f"{drop['rows_full']:,}", "rows_small": drop["rows_small"],
                 "mb_full": mb(drop["bytes_full"]), "mb_small": mb(drop["bytes_small"]),
                 "ratio": f"{drop['bytes_full'] / drop['bytes_small']:.0f}",
                 "right": pct(drop["agree_right"]),
                 "wrong": f"{100 * drop['agree_wrong']:.1f}"},
        "win": {f"w{r['window']}": {"a": pct(r["window_agreement"]), "p": ppl(r["window_perplexity"]),
                                    "fa": pct(r["first_agreement"]), "fp": ppl(r["first_perplexity"]),
                                    "kept": pct(r["kept_fraction"])} for r in win["rows"]},
        "open": {"window": win["openings_window"],
                 **{f"f{r['first']}": {"a": pct(r["agreement"]), "p": ppl(r["perplexity"])}
                    for r in win["openings"]}},
        "sink": {"mean": pct(sum(layers["on_first"]) / len(layers["on_first"])),
                 "max": pct(max(layers["on_first"])),
                 "max_layer": layers["on_first"].index(max(layers["on_first"])),
                 "fair": f"{100 / layers['tokens']:.2f}"},
        "rules": {}, "layers": {}, "cost": {}, "a100": {},
    }
    for r in rules["rows"]:
        v["rules"].setdefault(f"b{r['budget']}", {"mb": mb(r["bytes"])})[KEYS[r["rule"]]] = {
            "a": pct(r["agreement"]), "p": ppl(r["perplexity"])}
    v["rules"]["middle_layer"] = rules["middle_layer"]
    v["rules"]["smallest"] = min(r["budget"] for r in rules["rows"])
    need = layers["need"]
    v["layers"] = {"budget": layers["budget"], "count": len(need),
                   "max": f"{max(need):.0f}", "max_layer": need.index(max(need)),
                   "min": f"{min(need):.0f}", "min_layer": need.index(min(need)),
                   "spread": f"{max(need) / min(need):.0f}",
                   "share_max": pct(max(need) / layers["tokens"]),
                   **{k: {"a": pct(r["agreement"]), "p": ppl(r["perplexity"]), "mb": mb(r["bytes"]),
                          "most": max(r["budgets"]), "least": min(r["budgets"])}
                      for k, r in zip(("same", "need", "against"), layers["rows"], strict=True)}}
    for machine in ("spark", "a100"):
        cost = result(machine, CH, "05_cost")
        table = {f"c{r['context']}": {"full_mb": mb(r["full_bytes"]), "cap_mb": mb(r["capped_bytes"]),
                                      "full_ms": f"{r['full_ms']:.1f}", "cap_ms": f"{r['capped_ms']:.1f}",
                                      "saving": f"{r['full_bytes'] / r['capped_bytes']:.0f}",
                                      "faster": f"{r['full_ms'] / r['capped_ms']:.1f}"}
                 for r in cost["rows"]}
        if machine == "spark":
            v["cost"] = {"budget": f"{cost['budget']:,}", "row_kb": f"{cost['bytes_per_row'] / 1024:.0f}",
                         **table}
        else:
            a_win = result("a100", CH, "02_sliding_window")
            a_rules = result("a100", CH, "03_eviction_rules")
            a_layers = result("a100", CH, "04_layers")
            v["a100"] = {"cost": table,
                         "layers": {k: pct(r["agreement"]) for k, r in
                                    zip(("same", "need", "against"), a_layers["rows"], strict=True)},
                         "win": {f"w{r['window']}": {"a": pct(r["window_agreement"]),
                                                     "fa": pct(r["first_agreement"])}
                                 for r in a_win["rows"]},
                         "rules": {f"b{r['budget']}_{KEYS[r['rule']]}": pct(r["agreement"])
                                   for r in a_rules["rows"]}}
    return {"c15": v}
