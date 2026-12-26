"""Figures, animation, code panels, outputs and numbers for the chapter on KV cache memory."""

from __future__ import annotations

from bookkit import charts
from bookkit.svg import Fig

CH = "05-cache-memory"
CELL, GAP, TALL = 13, 5, 22  # one token row, the space between blocks, the height of a strip
KIND = {"data": "f-cell cached", "coming": "f-cell", "never": "f-cell waste", "free": "f-cell mask"}
FRAME_STEPS = [1, 2, 4, 5, 8, 10]


def _outline(f: Fig, x, y, w, h):
    f.o.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="none" '
               'stroke="var(--ink)" stroke-width="1.2"/>')


def _cells(snapshot: dict | None, blocks: int, size: int) -> list[list[tuple[str, str]]]:
    """What every row of every block is doing: (kind, letter)."""
    cells = [[("free", "")] * size for _ in range(blocks)]
    for seq in (snapshot or {"sequences": []})["sequences"]:
        marks = [("data", seq["name"])] * seq["rows"]
        marks += [("coming", seq["name"].lower())] * (seq["final"] - seq["rows"])
        marks += [("never", "x")] * (len(seq["blocks"]) * size - len(marks))
        for i, block in enumerate(seq["blocks"]):
            cells[block] = marks[i * size:(i + 1) * size]
    return cells


def _block_x(x: float, block: int, size: int) -> float:
    return x + block * (size * CELL + GAP)


def _strip(f: Fig, x, y, snapshot, blocks, size, new=()):
    """One pool at one moment, a block at a time. `new` blocks get a marigold bar underneath."""
    for b, rows in enumerate(_cells(snapshot, blocks, size)):
        bx = _block_x(x, b, size)
        for r, (kind, name) in enumerate(rows):
            f.rect(bx + r * CELL, y, CELL, TALL, KIND[kind])
            if name:
                f.text(bx + r * CELL + CELL / 2, y + 15, name,
                       "f-tick strong" if kind == "data" else "f-tick", "middle")
        _outline(f, bx, y, size * CELL, TALL)
        if b in new:
            f.rect(bx, y + TALL + 3, size * CELL, 5, "f-cell hot")


def _legend(f: Fig, x, y, bar=False):
    """The key to a strip. With bar=True a second line explains the marigold bar."""
    items = [("data", "A", "key and value stored"), ("coming", "a", "reserved, a token will come"),
             ("never", "x", "reserved, never used"), ("free", "", "free")]
    for kind, mark, label in items:
        f.rect(x, y - 12, CELL, 16, KIND[kind])
        _outline(f, x, y - 12, CELL, 16)
        if mark:
            f.text(x + CELL / 2, y, mark, "f-tick strong" if kind == "data" else "f-tick", "middle")
        f.text(x + CELL + 7, y + 1, label, "f-lbl small")
        x += CELL + 7 + 7.2 * len(label) + 18
    if bar:
        f.rect(20, y + 17, 30, 5, "f-cell hot")
        f.text(58, y + 25, "a block handed out at this step", "f-lbl small")


def _at(history: list[dict], step: int) -> dict | None:
    return next((s for s in history if s["step"] == step), None)


def three_wastes(r: dict) -> Fig:
    """The slab pool of the four-request example at two moments, with each kind of waste named."""
    size, blocks, hist = r["tiny_block"], r["tiny_blocks"], r["tiny"]
    d = r["tiny_requests"][3]
    need = d["prompt"] + d["limit"]
    f = Fig(720, 306, "Three kinds of waste in a pool of slabs")
    x = 20
    early, late = _at(hist, 4), _at(hist, 8)

    f.text(x, 24, "Step 4: three slabs fill the pool", "f-lbl head")
    _strip(f, x, 52, early, blocks, size)
    for seq in early["sequences"]:
        left = _block_x(x, seq["blocks"][0], size)
        f.text(left, 46, f"slab of {seq['name']}", "f-lbl small mute")
    a, b = early["sequences"][0], early["sequences"][1]
    never_x = _block_x(x, a["blocks"][0], size) + (a["rows"] + 4) * CELL
    f.wire([(never_x, 100), (never_x, 52 + TALL + 2)])
    f.text(never_x, 116, f"{len(a['blocks']) * size - a['final']} rows reserved for A, never used",
           "f-lbl small", "middle")
    coming_x = _block_x(x, b["blocks"][0], size) + (b["rows"] + 2.5) * CELL
    f.wire([(coming_x, 100), (coming_x, 52 + TALL + 2)])
    f.text(coming_x, 116, f"{b['final'] - b['rows']} rows waiting for B's tokens", "f-lbl small",
           "middle")

    f.text(x, 162, "Step 8: A and C have finished, B has not", "f-lbl head")
    _strip(f, x, 180, late, blocks, size)
    held = {blk for seq in late["sequences"] for blk in seq["blocks"]}
    runs, start = [], None
    for blk in range(blocks + 1):  # runs of free blocks
        if blk < blocks and blk not in held:
            start = blk if start is None else start
        elif start is not None:
            runs.append((start, blk - start))
            start = None
    for first, count in runs:
        mid = _block_x(x, first, size) + (count * (size * CELL + GAP) - GAP) / 2
        f.text(mid, 222, f"{count * size} free rows", "f-lbl small", "middle")
    total = sum(count for _, count in runs) * size
    f.rect(x, 240, 30, 24, "f-chip hot")
    f.text(x + 15, 257, "D", "f-lbl", "middle")
    f.text(x + 40, 257, f"needs a slab of {need} rows in one piece. {total} rows are free, "
           "and it still has to wait.", "f-lbl small")
    _legend(f, x, 292)
    return f


def shares(rows: list[tuple[str, dict, float]], label: str) -> Fig:
    """One stacked bar per way of handing out memory: what the rows of the pool are doing."""
    parts = [("data", "f-cell hot", "hold a key and a value"),
             ("coming", "f-cell", "reserved, a token will come"),
             ("never", "f-cell waste", "reserved, never used"),
             ("slack", "f-cell", "unfilled end of a last block"),
             ("free", "f-cell mask", "free")]
    x0, w = 20, 680
    f = Fig(720, 6 + len(rows) * 128, label)
    for i, (name, share, running) in enumerate(rows):
        y = 34 + i * 128
        f.text(x0, y - 10, f"{name}: {running:.0f} sequences running at once", "f-lbl head")
        x, lx, ly = x0, x0, y + 46
        for key, cls, text in parts:
            if share[key] <= 0:
                continue
            f.rect(x, y, share[key] * w, 30, cls)
            x += share[key] * w
            entry = f"{share[key]:.1%} {text}"
            if lx + 20 + 6.9 * len(entry) > x0 + w:  # no room left on this line of the key
                lx, ly = x0, ly + 22
            f.rect(lx, ly, 14, 14, cls)
            _outline(f, lx, ly, 14, 14)
            f.text(lx + 20, ly + 12, entry, "f-lbl small")
            lx += 20 + 6.9 * len(entry) + 18
        _outline(f, x0, y, w, 30)
    f.h = ly + 32
    return f


def read_path(r: dict) -> Fig:
    """Writing one row and reading all rows through a block table. The numbers are sequence B's."""
    size, n_blocks = r["block_size"], r["pool_blocks"]
    seq = r["tables"][1]
    table, length = seq["blocks"], seq["length"]
    owner = {b: t["name"] for t in r["tables"] for b in t["blocks"]}
    last = length - 1
    entry, row = last // size, last % size
    hot = table[entry]
    mid = 170
    f = Fig(340, 560, "Writing and reading keys and values through a block table")

    f.tag(20, 10, f"block table of sequence {seq['name']}")
    bw = 288 / len(table)
    for i, block in enumerate(table):
        f.text(26 + i * bw + bw / 2, 46, i, "f-tick", "middle")
        f.rect(26 + i * bw, 52, bw, 28, "f-box")
        f.text(26 + i * bw + bw / 2, 71, block, "f-mono", "middle")

    cols, cw, ch, px, py = 12, 25, 20, 20, 204
    hx = px + (hot % cols) * cw + cw / 2
    with f.step(1):
        f.text(20, 106, f"token {last} of {seq['name']}:", "f-lbl small")
        f.text(20, 124, f"{last} // {size} = entry {entry},  {last} % {size} = row {row}", "f-mono")
        end = 26 + entry * bw + bw / 2
        f.wire([(end, 80), (end, 154), (mid + 101, 154)])
        f.op(mid, 154, f"write block {hot}, row {row}", 200)
        f.wire([(mid, 171), (mid, 186), (hx, 186), (hx, py - 2)])
        f.badge(52, 154, 1)

    rows_in_pool = n_blocks // cols
    for b in range(n_blocks):
        cx, cy = px + (b % cols) * cw, py + (b // cols) * ch
        mine = owner.get(b) == seq["name"]
        f.rect(cx, cy, cw, ch, "f-cell hot" if b == hot else "f-cell cached" if mine
               else "f-cell" if b in owner else "f-cell mask")
        f.text(cx + cw / 2, cy + 14, b, "f-tick strong" if mine else "f-tick", "middle")
    _outline(f, px, py, cols * cw, rows_in_pool * ch)
    bottom = py + rows_in_pool * ch
    f.tag(px, bottom + 8, "the pool")
    f.text(mid + 12, bottom + 21, f"{n_blocks} blocks of {size} rows", "f-lbl small mute")

    gy, cell = bottom + 96, 7
    gx = mid - (len(table) * (size * cell + 4) - 4) / 2
    with f.step(2):
        f.wire([(mid, bottom), (mid, bottom + 33)])
        f.op(mid, bottom + 51, "K = pool.K[layer][table]", 214)
        f.wire([(mid, bottom + 68), (mid, gy - 2)])
        for i, block in enumerate(table):
            bx = gx + i * (size * cell + 4)
            for k in range(size):
                f.rect(bx + k * cell, gy, cell, 18,
                       "f-cell cached" if i * size + k < length else "f-cell mask")
            _outline(f, bx, gy, size * cell, 18)
            f.text(bx + size * cell / 2, gy + 32, block, "f-tick", "middle")
        f.badge(46, bottom + 51, 2)

    ay = gy + 76
    with f.step(3):
        f.wire([(mid, gy + 40), (mid, ay - 17)])
        f.op(mid + 10, ay, f"q * K\u1d40, rows after {last} hidden", 244)
        f.badge(40, ay, 3)

    f.swatch(20, ay + 44, "f-cell cached", f"rows and blocks of {seq['name']}")
    f.swatch(190, ay + 44, "f-cell", "other sequences")
    f.swatch(20, ay + 68, "f-cell mask", "free, or not written yet")
    f.swatch(190, ay + 68, "f-cell hot", "being written")
    f.h = ay + 84
    return f


def sharing_tables(r: dict) -> Fig:
    """Block tables that begin with the same blocks, and the one block each user had to copy."""
    prefix, refs = r["prefix_blocks"], r["prefix_refs"]
    shown = [("system prompt", prefix)] + [(f"user {n}", t) for n, t in zip("ABC", r["tables"][:3],
                                                                           strict=True)]
    bw, x0 = 62, 150
    f = Fig(720, 80 + len(shown) * 46, "Block tables that share a prefix")
    f.text(x0, 22, "block table: the physical block of each logical block", "f-lbl small mute")
    full = len(prefix) - 1
    for i, (name, table) in enumerate(shown):
        y = 36 + i * 46
        f.text(x0 - 12, y + 20, name, "f-lbl", "end")
        for j, block in enumerate(table):
            is_shared = j < full and block == prefix[j]
            f.rect(x0 + j * bw, y, bw - 6, 30, "f-chip hot" if is_shared else "f-chip")
            f.text(x0 + j * bw + (bw - 6) / 2, y + 20, block, "f-mono", "middle")
        if i and table[full] != prefix[full]:
            f.text(x0 + full * bw + (bw - 6) / 2, y + 42, "a copy", "f-tick", "middle")
    y = 36 + len(shown) * 46 + 14
    f.rect(x0, y - 12, 14, 14, "f-chip hot")
    f.text(x0 + 22, y, f"blocks {prefix[0]} to {prefix[full - 1]} are stored once and used by "
           f"{refs[0]} tables", "f-lbl small")
    return f


def sharing_chart(r: dict) -> Fig:
    """Cache held for users with a common system prompt, with and without sharing."""
    gb = 2**30
    series = [("private copies", [row["private_bytes"] / gb for row in r["rows"]], "a"),
              ("prefix shared", [row["shared_bytes"] / gb for row in r["rows"]], "b")]
    f = charts.line_chart("Cache memory for users who share a system prompt",
                          [str(row["users"]) for row in r["rows"]], series,
                          "GB of cache", "users with the same system prompt", end_labels=False)
    for i, (name, values, cls) in enumerate(series):  # a key in the empty corner of the chart
        y = 60 + i * 22
        f.o.append(f'<circle cx="92" cy="{y - 4}" r="4" class="f-dot {cls}"/>')
        f.text(104, y, f"{name}: {values[-1]:.1f} GB for {r['rows'][-1]['users']} users",
               "f-tick strong")
    return f


def radix_tree(r: dict) -> Fig:
    """The small radix tree the script printed: runs of tokens, shared where sequences agree."""
    f = Fig(720, 230, "A radix tree of three token sequences")
    col, bw, bh = 200, 120, 34
    rows = iter(range(100))

    def place(nodes, depth, parent):
        ys = []
        for node in nodes:
            kids = node["children"]
            x = 150 + depth * col
            y = sum(place(kids, depth + 1, None)) / len(kids) if kids else 40 + next(rows) * 56
            node["xy"] = (x, y)
            ys.append(y)
        return ys

    def draw(nodes, parent):
        for node in nodes:
            x, y = node["xy"]
            f.wire([(parent[0], parent[1]), (x - 1, y)])
            f.rect(x, y - bh / 2, bw, bh, "f-chip hot" if node["children"] else "f-chip")
            f.text(x + bw / 2, y + 5, "  ".join(str(t) for t in node["tokens"]), "f-mono", "middle")
            draw(node["children"], (x + bw, y))

    ys = place(r["tiny_tree"], 0, None)
    root = (70, sum(ys) / len(ys))
    f.o.append(f'<circle cx="{root[0] - 8:g}" cy="{root[1]:g}" r="8" class="f-badge"/>')
    f.text(root[0] - 8, root[1] + 26, "start", "f-lbl small", "middle")
    draw(r["tiny_tree"], root)
    f.rect(20, 204, 14, 14, "f-chip hot")
    f.text(42, 216, "a run of tokens that more than one sequence begins with: stored once",
           "f-lbl small")
    return f


def prefix_chart(r: dict) -> Fig:
    """Share of prompt tokens found in the cache, by cache budget, for both indexes."""
    series = [("block hashes", [100 * row["hash"] for row in r["rows"]], "a"),
              ("radix tree", [100 * row["tree"] for row in r["rows"]], "b")]
    f = charts.line_chart("Prefill saved by finding cached prefixes",
                          [f"{row['budget']:,}" for row in r["rows"]], series,
                          "% of prompt tokens found in the cache", "tokens of cache kept",
                          end_labels=False)
    for i, (name, values, cls) in enumerate(series):
        y = 228 + i * 20  # the empty corner below the lines
        f.o.append(f'<circle cx="262" cy="{y - 4}" r="4" class="f-dot {cls}"/>')
        f.text(274, y, f"{name}: {values[-1]:.1f}% with the largest cache", "f-tick strong")
    return f


def frame(slab: list[dict], paged: list[dict], r: dict, step: int) -> Fig:
    """Both pools at one step of the four-request example."""
    size, blocks = r["tiny_block"], r["tiny_blocks"]
    f = Fig(720, 290, f"Slabs and blocks on demand at step {step}")
    x = 20
    f.text(700, 22, f"step {step}", "f-lbl head", "end")
    for y, title, hist, mark in ((54, "Slabs: room for the longest answer, reserved up front", slab, False),
                                 (156, "Blocks on demand: one more when the last one is full", paged, True)):
        now, before = _at(hist, step), _at(hist, step - 1)
        old = {s["name"]: set(s["blocks"]) for s in (before or {"sequences": []})["sequences"]}
        new = {b for s in (now or {"sequences": []})["sequences"]
               for b in s["blocks"] if b not in old.get(s["name"], set())} if mark else set()
        f.text(x, y - 12, title, "f-lbl head")
        _strip(f, x, y, now, blocks, size, new)
        waiting = (now or {"waiting": []})["waiting"]
        if waiting:
            f.rect(x, y + 36, 26, 22, "f-chip hot")
            f.text(x + 13, y + 52, waiting[0], "f-lbl", "middle")
            f.text(x + 34, y + 52, "is waiting for memory", "f-lbl small")
        elif now is None:
            f.text(x, y + 52, "every answer is finished", "f-lbl small mute")
        else:
            f.text(x, y + 52, "nobody is waiting", "f-lbl small mute")
    _legend(f, x, 250, bar=True)
    return f


def captions(slab: list[dict], paged: list[dict], r: dict) -> dict[int, str]:
    size = r["tiny_block"]
    d = r["tiny_requests"][3]
    need = d["prompt"] + d["limit"]
    free8 = (r["tiny_blocks"] - sum(len(s["blocks"]) for s in _at(slab, 8)["sequences"])) * size
    hole5 = (r["tiny_blocks"] - sum(len(s["blocks"]) for s in _at(slab, 5)["sequences"])) * size
    done = paged[-1]["step"]
    return {
        1: "A, B and C arrive. Slabs fill the whole pool at once. Blocks cover only the prompts.",
        2: "Each sequence gains a token. B's first block was full, so B is handed a second one.",
        4: "A and C each fill a block and get another. A's answer ends on this step.",
        5: f"D arrives needing {need} rows. A's slab left {hole5} free: too small. "
           "With blocks, D takes the ones A just gave back.",
        8: f"C has finished too. {free8} rows are free among the slabs, in two pieces, "
           f"and D still waits.",
        10: f"B is gone and D finally gets its slab. With blocks, all four answers were "
            f"finished at step {done}.",
    }


def figures(result) -> dict:
    waste = result("spark", CH, "01_slab_waste")
    eq = result("spark", CH, "02_paged_equivalence")
    both = result("spark", CH, "03_slab_vs_paged")
    share = result("spark", CH, "05_prefix_sharing")
    size = result("spark", CH, "06_block_size")
    return {
        "c05_three_wastes": three_wastes(waste),
        "c05_slab_share": shares([("Slabs", waste["stats"]["share"], waste["stats"]["mean_running"])],
                                 "What the rows of the pool are doing under slab allocation"),
        "c05_read_path": read_path(eq),
        "c05_shares": shares([("Slabs", both["slab"]["share"], both["slab"]["mean_running"]),
                              ("Blocks on demand", both["paged"]["share"],
                               both["paged"]["mean_running"])],
                             "What the rows of the pool are doing, slabs against blocks on demand"),
        "c05_sharing_tables": sharing_tables(share),
        "c05_sharing": sharing_chart(share),
        "c05_radix_tree": radix_tree(result("spark", CH, "07_prefix_index")),
        "c05_prefix_hits": prefix_chart(result("spark", CH, "07_prefix_index")),
        "c05_block_size": charts.bar_chart(
            "Sequences that fit, by block size",
            [str(row["block_size"]) for row in size["fit"]],
            [row["running"] for row in size["fit"]],
            "sequences running at once", "token rows in a block"),
        "c05_read_cost": charts.bar_chart(
            "Time of one attention step, by cache layout",
            ["contiguous"] + [str(row["block_size"]) for row in size["read"]],
            [size["contiguous_ms"]] + [row["ms"] for row in size["read"]],
            "ms for one attention step", "token rows in a block", fmt="{:.2f}"),
    }


def animations(result) -> dict:
    waste = result("spark", CH, "01_slab_waste")
    slab, paged = waste["tiny"], result("spark", CH, "03_slab_vs_paged")["tiny"]
    text = captions(slab, paged, waste)
    return {"c05_paging": [(frame(slab, paged, waste, s), text[s]) for s in FRAME_STEPS]}


PANELS = {
    "c05_read": ("c05_read_path", "code/05-cache-memory/block_pool.py",
                 ("def write(self, layer", "return K, V  # (B, H, S, d)"),
                 {1: ["at = (self.to_block", "K[at]", "V[at]"], 2: ["[self.table]"],
                  3: ["flat = ", "K.reshape", "V.reshape"]}, "code-wide"),
}

LISTINGS = {
    "c05_slab_admit": ("code/05-cache-memory/kv_server.py", "SlabMemory.admit"),
    "c05_pool": ("code/05-cache-memory/block_pool.py",
                 ("def allocate(self)", "self.free.append(block)")),
    "c05_append": ("code/05-cache-memory/block_pool.py", "BlockTable.append"),
    "c05_attention": ("code/05-cache-memory/paged_gpt.py", "Attention.forward"),
    "c05_fork": ("code/05-cache-memory/block_pool.py", "BlockTable.fork"),
    "c05_copy": ("code/05-cache-memory/block_pool.py", "BlockPool.copy"),
    "c05_radix_insert": ("code/05-cache-memory/prefix_index.py", "RadixTree.insert"),
    "c05_hash_keys": ("code/05-cache-memory/prefix_index.py", "BlockHashIndex.keys"),
    "c05_grow": ("code/05-cache-memory/kv_server.py",
                 ("# 2. Every running sequence", "seq.table.append(1)")),
}

OUTPUTS = {
    "c05_slab_tiny": ("spark", CH, "01_slab_waste", ("Four requests", "waiting: ")),
    "c05_slab_real": ("spark", CH, "01_slab_waste", (" token rows:", "in one piece")),
    "c05_equivalence": ("spark", CH, "02_paged_equivalence"),
    "c05_paged_tiny": ("spark", CH, "03_slab_vs_paged", ("four requests", "waiting: ")),
    "c05_both": ("spark", CH, "03_slab_vs_paged", ("token rows and a long line", "Paged allocation kept")),
    "c05_serve": ("spark", CH, "04_serve_real_tokens"),
    "c05_sharing_tiny": ("spark", CH, "05_prefix_sharing", ("users, a shared prefix", "same answers")),
    "c05_sharing_real": ("spark", CH, "05_prefix_sharing", ("At full size", " GB, shared")),
    "c05_radix_tiny": ("spark", CH, "07_prefix_index", ("Three sequences", "longest cached")),
    "c05_prefix_hits": ("spark", CH, "07_prefix_index", ("requests,", "cache of 64000")),
    "c05_block_fit": ("spark", CH, "06_block_size", ("steps measured", "block size 1024")),
    "c05_block_read": ("spark", CH, "06_block_size", ("One attention step", "block size 256")),
}


def variables(result) -> dict:
    waste = result("spark", CH, "01_slab_waste")
    eq = result("spark", CH, "02_paged_equivalence")
    both = result("spark", CH, "03_slab_vs_paged")
    share = result("spark", CH, "05_prefix_sharing")
    slab, paged = both["slab"], both["paged"]

    def pct(share: float) -> str:
        return f"{share * 100:.1f}"

    rows = waste["pool_blocks"] * waste["block_size"]
    reqs = waste["tiny_requests"]
    v: dict = {
        "row_kb": waste["row_bytes"] // 1024,
        "block_mb": f"{waste['row_bytes'] * waste['block_size'] / 2**20:.2f}",
        "block_size": waste["block_size"], "pool_rows": f"{rows:,}",
        "pool_blocks": f"{waste['pool_blocks']:,}",
        "pool_gb": f"{rows * waste['row_bytes'] / 2**30:.0f}",
        "tiny": {"rows": waste["tiny_blocks"] * waste["tiny_block"], "block": waste["tiny_block"],
                 "blocks": waste["tiny_blocks"],
                 "d_need": reqs[3]["prompt"] + reqs[3]["limit"],
                 "slab_d_step": next(s["step"] for s in waste["tiny"]
                                     if any(q["name"] == "D" for q in s["sequences"])),
                 "paged_d_step": next(s["step"] for s in both["tiny"]
                                      if any(q["name"] == "D" for q in s["sequences"])),
                 "slab_end": waste["tiny"][-1]["step"], "paged_end": both["tiny"][-1]["step"]},
        "slab": {"running": f"{slab['mean_running']:.0f}", "data": pct(slab["share"]["data"]),
                 "coming": pct(slab["share"]["coming"]), "never": pct(slab["share"]["never"]),
                 "free": pct(slab["share"]["free"]),
                 "idle": pct(1 - slab["share"]["data"]),
                 "waiting": f"{slab['waiting'] / slab['measured'] * 100:.0f}",
                 "on_gaps": f"{slab['waiting_on_gaps'] / max(1, slab['waiting']) * 100:.0f}",
                 "completed": f"{slab['completed']:,}", "tokens": f"{slab['tokens']:,}"},
        "paged": {"running": f"{paged['mean_running']:.0f}", "data": pct(paged["share"]["data"]),
                  "slack": pct(paged["share"]["slack"]), "free": pct(paged["share"]["free"]),
                  "completed": f"{paged['completed']:,}", "tokens": f"{paged['tokens']:,}",
                  "preempted": paged["preempted"], "redone": f"{paged['redone']:,}",
                  "redone_pct": f"{paged['redone'] / paged['tokens'] * 100:.1f}",
                  "gain": f"{paged['mean_running'] / slab['mean_running']:.1f}"},
        "eq": {"in_use": eq["in_use"],
               "pool": eq["pool_blocks"], "block": eq["block_size"],
               "b_len": eq["tables"][1]["length"], "b_blocks": len(eq["tables"][1]["blocks"])},
        "share": {"system": share["system"], "users": share["users"],
                  "full": share["system"] // share["block_size"],
                  "partial": share["system"] % share["block_size"],
                  "private_blocks": share["private_blocks"], "shared_blocks": share["shared_blocks"],
                  "refs": share["prefix_refs"][0], "copied": share["copied"],
                  "big_system": f"{share['big_system']:,}", "turn": share["turn"],
                  **{f"u{row['users']}": {
                      "private": f"{row['private_bytes'] / 2**30:.1f}",
                      "shared": f"{row['shared_bytes'] / 2**30:.1f}",
                      "saved": f"{(1 - row['shared_bytes'] / row['private_bytes']) * 100:.0f}"}
                     for row in share["rows"]}},
    }
    for m in ("spark", "a100"):
        eng = result(m, CH, "04_serve_real_tokens")
        size = result(m, CH, "06_block_size")
        v[m] = {
            "eng": {"requests": eng["requests"], "tokens": f"{eng['tokens']:,}",
                    "sample": eng["sample"], "preempted": eng["paged"]["preempted"],
                    "passes_gain": f"{eng['slab']['decode_passes'] / eng['paged']['decode_passes']:.1f}",
                    "time_gain": f"{eng['slab']['seconds'] / eng['paged']['seconds']:.1f}",
                    "pass_cost": f"{eng['paged']['ms_per_decode'] / eng['slab']['ms_per_decode']:.1f}",
                    **{name: {"passes": f"{eng[name]['decode_passes']:,}",
                              "batch": f"{eng[name]['batch']:.0f}",
                              "ms": f"{eng[name]['ms_per_decode']:.1f}",
                              "decode_s": f"{eng[name]['decode_ms'] / 1000:.1f}",
                              "prefill_s": f"{eng[name]['prefill_ms'] / 1000:.1f}",
                              "s": f"{eng[name]['seconds']:.1f}"} for name in ("slab", "paged")}},
            "read": {"batch": size["batch"], "tokens": f"{size['tokens']:,}",
                     "contiguous": f"{size['contiguous_ms']:.2f}",
                     **{f"b{row['block_size']}": {"ms": f"{row['ms']:.2f}", "ratio": f"{row['ratio']:.1f}"}
                        for row in size["read"]}},
        }
    px = result("spark", CH, "07_prefix_index")
    best, least = px["rows"][-1], px["rows"][0]
    v["px"] = {"requests": px["requests"], "prompt_tokens": f"{px['prompt_tokens']:,}",
               "tree_best": f"{best['tree'] * 100:.1f}", "hash_best": f"{best['hash'] * 100:.1f}",
               "tree_least": f"{least['tree'] * 100:.1f}", "hash_least": f"{least['hash'] * 100:.1f}",
               "budget_best": f"{best['budget']:,}", "budget_least": f"{least['budget']:,}",
               "tiny_match": px["tiny_match"]}
    fit = result("spark", CH, "06_block_size")["fit"]
    v["fit"] = {f"b{row['block_size']}": {"running": f"{row['running']:.0f}",
                                          "slack": f"{row['slack'] * 100:.1f}",
                                          "entries": f"{row['entries']:.0f}"} for row in fit}
    return {"c05": v}
