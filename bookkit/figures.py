"""Every diagram in the book. Each function returns a Fig; build.py writes them out."""

from __future__ import annotations

from bookkit.svg import ROW, Fig


def attention(cached: bool) -> Fig:
    """Self-attention as a data flow. cached=False: every token at once. cached=True: one new
    token, with the keys and values of earlier tokens read from the cache."""
    n = 1 if cached else 7  # token rows of the tensors computed in this pass
    hd = "1" if cached else "S"
    hn = n * ROW
    XQ, XK, XV = 110, 310, 510
    f = Fig(620, 10, "Attention for one new token, with a KV cache" if cached
            else "Attention over all tokens at once")

    y = 34
    f.tensor(XK - 72, y, "D", hd, "new token x" if cached else "all tokens x", rows=n, wl_dx=-44)
    bus = y + hn + 34
    f.wire([(XK, y + hn), (XK, bus)], arrow=False)
    f.wire([(XQ, bus), (XV, bus)], arrow=False)
    op_y = bus + 42
    t_y = op_y + 17 + 36
    t_bot = t_y + hn

    with f.step(1):
        for X, w_name, t_name in ((XQ, "W_Q", "q"), (XK, "W_K", "k"), (XV, "W_V", "v")):
            f.wire([(X, bus), (X, op_y - 17)])
            f.op(X, op_y, f"* {w_name}")
            f.wire([(X, op_y + 17), (X, t_y - 1)])
            f.tensor(X - 48, t_y, "d", hd, t_name, rows=n, stack=True, name_pos="left", wl_dx=-30)
        f.badge(XQ - 82, op_y, 1)

    src_bot = t_bot
    if cached:
        cache_y = t_bot + 66
        last = cache_y + 7 * ROW - ROW / 2
        f.rect(XK - 100, cache_y - 46, XV + 108 - (XK - 100), 7 * ROW + 46 + 50, "f-panel")
        f.text(XK + 14, cache_y + 7 * ROW + 40, "KV cache, kept between steps", "f-lbl small")
        with f.step(2):
            for X, name in ((XK, "K"), (XV, "V")):
                f.tensor(X - 48, cache_y, "d", "S", name, rows=7, cached=6, stack=True, wl_dx=-30)
                f.wire([(X, t_bot), (X, t_bot + 28), (X + 80, t_bot + 28), (X + 80, last),
                        (X + 49, last)])
            f.text(XK + 88, last + 4, "append", "f-lbl small")
            f.badge(XK + 104, cache_y + 14, 2)
        src_bot = cache_y + 7 * ROW

    drop = 66 if cached else 30  # leave the cache panel before turning
    s_y = src_bot + (104 if cached else 72 + hn / 2)
    with f.step(3):
        f.wire([(XQ, t_bot), (XQ, s_y), (130, s_y)])
        f.wire([(XK, src_bot), (XK, src_bot + drop), (240, src_bot + drop), (240, s_y - 17)])
        f.op(205, s_y, "q * K\u1d40, softmax", 150)
        f.wire([(280, s_y), (312, s_y)])
        f.tensor(312, s_y - hn / 2, "S", hd, "attention weights", rows=n, stack=True,
                 causal=not cached, hl="right")
        f.badge(205, s_y + 36, 3)

    o_y = s_y + 17 + 44
    j_y = o_y + hn + 52
    f_y = j_y + 17 + 34
    with f.step(4):
        f.wire([(408 if cached else 426, s_y), (XV - 60, s_y)])
        f.wire([(XV, src_bot), (XV, s_y - 17)])
        f.op(XV, s_y, "weights * V", 120)
        f.wire([(XV, s_y + 17), (XV, o_y - 1)])
        f.tensor(XV - 48, o_y, "d", hd, "per head", rows=n, stack=True, name_pos="left", wl_dx=-30)
        f.wire([(XV, o_y + hn), (XV, j_y - 17)])
        f.op(XV, j_y, "join heads, * W_O", 170)
        f.wire([(XV, j_y + 17), (XV, f_y - 1)])
        f.tensor(XV - 72, f_y, "D", hd, "output", rows=n, name_pos="left")
        f.badge(XV + 82, s_y, 4)

    if cached:
        f.swatch(30, j_y, "f-cell cached", "read from the cache")
        f.swatch(30, j_y + 26, "f-cell", "computed this step")
    else:
        f.swatch(30, j_y, "f-cell cached", "a token may look here")
        f.swatch(30, j_y + 26, "f-cell mask", "masked: the future")
    f.h = f_y + hn + 34
    return f


def flow(label: str, steps: list[tuple[str, str]], loop: tuple[int, int] | None = None) -> Fig:
    """A vertical run of numbered steps. loop=(i, j) draws a repeat arrow from step j to i."""
    bw, bh, gap, x = 270, 56, 28, 50
    f = Fig(410, 24 + len(steps) * (bh + gap), label)
    centres = []
    for i, (title, sub) in enumerate(steps):
        y = 16 + i * (bh + gap)
        centres.append(y + bh / 2)
        with f.step(i + 1):
            f.box(x, y, bw, bh, title, sub, big=True)
            f.badge(x - 26, y + bh / 2, i + 1)
        if i < len(steps) - 1:
            f.wire([(x + bw / 2, y + bh), (x + bw / 2, y + bh + gap - 1)])
    if loop:
        a, b = centres[loop[0] - 1], centres[loop[1] - 1]
        f.wire([(x + bw, b), (x + bw + 30, b), (x + bw + 30, a), (x + bw + 1, a)])
        f.text(x + bw + 38, (a + b) / 2 + 4, "repeat", "f-lbl")
    return f


def naive_triangle(result: dict) -> Fig:
    """One row per generation step: what was fed in, and how little of it was new."""
    steps, cell, x0 = result["steps"], 24, 78
    widest = max(s["positions_fed"] for s in steps)
    f = Fig(x0 + widest * cell + 190, 36 + len(steps) * (cell + 6) + 44,
            "Positions fed to the model at each step")
    for i, s in enumerate(steps):
        y = 30 + i * (cell + 6)
        fed = s["positions_fed"]
        f.text(x0 - 12, y + 16, f"step {s['step']}", "f-lbl small", "end")
        for c in range(fed):
            new = i == 0 or c == fed - 1
            f.rect(x0 + c * cell, y, cell, cell, "f-cell hot" if new else "f-cell waste")
        note = f"{fed} fed, all new" if i == 0 else f"{fed} fed, {fed - 1} redone"
        f.text(x0 + fed * cell + 12, y + 16, note, "f-lbl small mute")
    f.text(x0, 18, "token positions", "f-lbl small mute")
    yl = 30 + len(steps) * (cell + 6) + 22
    f.swatch(x0, yl, "f-cell hot", "new work")
    f.swatch(x0 + 130, yl, "f-cell waste", "the same result as last step, computed again")
    return f


def timeline(result: dict) -> Fig:
    """The measured time of every token of one answer, laid end to end."""
    times = result["token_ms"]
    total = sum(times)
    x0, w, y = 30, 640, 60
    scale = w / total
    f = Fig(700, 170, "Time to first token and time per output token")
    x = x0
    for i, ms in enumerate(times):
        f.rect(x, y, ms * scale, 34, "f-bar ink" if i == 0 else "f-bar")
        x += ms * scale
    first = times[0] * scale
    f.text(x0, y - 34, f"first token: {times[0]:.0f} ms", "f-lbl small")
    f.wire([(x0 + first / 2, y - 28), (x0 + first / 2, y - 2)])
    f.text(x0 + first + 8, y - 10,
           f"then one pass every {result['tpot_ms']:.0f} ms, {len(times) - 1} more times",
           "f-lbl small")
    f.line(x0, y + 50, x0 + w, y + 50, "f-axis")
    for ms in range(0, int(total) + 1, 250):
        f.line(x0 + ms * scale, y + 46, x0 + ms * scale, y + 54, "f-axis")
        f.text(x0 + ms * scale, y + 70, f"{ms}", "f-tick", "middle")
    f.text(x0 + w, y + 90, "milliseconds since the request arrived", "f-tick", "end")
    return f


def cache_growth(bytes_per_token: int) -> Fig:
    """The K tensor of one head after 5, 6 and 7 tokens: one more row each step."""
    f = Fig(640, 190, "The cache grows by one row per token")
    for i, rows in enumerate((5, 6, 7)):
        x = 70 + i * 200
        f.tensor(x, 40, "d", "S", f"after {rows} tokens", rows=rows, cached=rows - 1)
        if i < 2:
            f.wire([(x + 112, 70), (x + 164, 70)])
            f.text(x + 138, 62, "+1 token", "f-lbl small", "middle")
    f.text(70, 174, f"Every row is paid for in every head of every layer: "
           f"{bytes_per_token / 1024:.0f} KB per token for this model", "f-lbl small mute")
    return f


def formula(mem: dict) -> Fig:
    """The memory formula, one box per factor, with this model's numbers filled in."""
    parts = [("2", None, "K and V"), (str(mem["layers"]), "L", "layers"),
             (str(mem["kv_heads"]), "H", "KV heads"), (str(mem["head_dim"]), "d", "values per head"),
             ("S", "S", "tokens so far"), ("2", None, "bytes per value")]
    bw, gap, x0 = 96, 24, 14
    f = Fig(x0 * 2 + len(parts) * bw + (len(parts) - 1) * gap, 168, "The KV cache memory formula")
    for i, (value, dim, caption) in enumerate(parts):
        x = x0 + i * (bw + gap)
        f.rect(x, 34, bw, 62, "f-box")
        if dim:
            for xa, ya, xb, yb in ((x, 34, x + bw, 34), (x, 96, x + bw, 96)):
                f.line(xa, ya, xb, yb, f"f-edge e{dim}")
            f.text(x + bw / 2, 24, "H_kv" if dim == "H" else dim, f"f-dim d{dim}", "middle")
        f.text(x + bw / 2, 73, value, "f-lbl big", "middle")
        f.text(x + bw / 2, 114, caption, "f-lbl small", "middle")
        if i < len(parts) - 1:
            f.text(x + bw + gap / 2, 72, "*", "f-lbl big", "middle")
    f.text(x0, 152, f"= {mem['bytes_per_token'] / 1024:.0f} KB for every token of every sequence",
           "f-lbl")
    return f


def shape_demo() -> Fig:
    """How the book draws tensors: to scale, with coloured edges and one stack per head."""
    f = Fig(700, 190, "How tensors are drawn in this book")
    f.tensor(60, 50, "D", "S", "one row per token")
    f.tensor(300, 86, "D", "1", "a single token")
    f.tensor(520, 60, "d", "S", "one copy per head", stack=True)
    f.text(60, 176, "Tall means many tokens. Wide means many features. "
           "The colour of an edge is the colour of its letter.", "f-lbl small mute")
    return f
