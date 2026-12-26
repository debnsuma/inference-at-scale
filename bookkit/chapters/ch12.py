"""Chapter 12: one model on several GPUs. Figures, animations, panels and numbers."""

from __future__ import annotations

import math
from html import escape

from bookkit import charts
from bookkit.figures import flow
from bookkit.svg import Fig

CH = "12-multi-gpu-serving"
RUN = "code/12-multi-gpu-serving"
COUNTS = (1, 2, 4, 8)


def _mixed(f: Fig, x, y, parts, anchor="start"):
    """One line of text whose pieces have different styles, such as a coloured dimension."""
    spans = "".join(f'<tspan class="{cls}">{escape(t)}</tspan>' for t, cls in parts)
    f.o.append(f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" xml:space="preserve">{spans}</text>')


def _edges(f: Fig, x, y, w, h, wdim, hdim):
    """Coloured edges for a hand-drawn tensor: wdim along the width, hdim along the height."""
    for x1, y1, x2, y2, dim in ((x, y, x + w, y, wdim), (x, y + h, x + w, y + h, wdim),
                                (x, y, x, y + h, hdim), (x + w, y, x + w, y + h, hdim)):
        f.line(x1, y1, x2, y2, f"f-edge e{dim}" if dim else "f-axis")


def _gpu_row(f: Fig, x0, y0, n=4, w=70, h=126, gap=24):
    """n GPU boxes side by side. Returns the left edge of each."""
    xs = [x0 + i * (w + gap) for i in range(n)]
    for i, x in enumerate(xs):
        f.rect(x, y0, w, h, "f-box soft")
        f.text(x + w / 2, y0 + h + 15, f"GPU {i}", "f-tick", "middle")
    return xs


# ---------------------------------------------------------------- the four ways, side by side

def four_ways() -> Fig:
    """Where the weights of one model go under each scheme, on four GPUs, drawn to scale."""
    f = Fig(760, 480, "Four ways to put one model on four GPUs")
    rows, rh, bw = 8, 12, 48  # the model: 8 layers tall, 48 wide
    cells = [(20, 14, "Independent replicas", "a whole copy on every GPU",
              "nothing crosses a link"),
             (400, 14, "Layers split in sequence", "each GPU holds a run of layers",
              "1 vector per hop"),
             (20, 256, "Matrices split inside every layer", "each GPU holds a slice of every layer",
              "an all-reduce after every half layer"),
             (400, 256, "Experts placed on different GPUs", "each GPU holds some of the experts",
              "a vector out and back per expert visited")]
    for k, (x0, y0, title, what, cost) in enumerate(cells):
        f.text(x0, y0 + 16, title, "f-lbl head")
        xs = _gpu_row(f, x0, y0 + 30)
        top = y0 + 40
        for i, x in enumerate(xs):
            if k == 0:
                for r in range(rows):
                    f.rect(x + 11, top + r * rh, bw, rh, "f-cell")
            elif k == 1:
                for r in range(rows):
                    mine = r // 2 == i
                    f.rect(x + 11, top + r * rh, bw, rh, "f-cell" if mine else "f-chip ghost")
            elif k == 2:
                f.rect(x + 11, top, bw, rows * rh, "f-chip ghost")
                for r in range(rows):
                    f.rect(x + 11 + i * bw / 4, top + r * rh, bw / 4, rh, "f-cell")
            else:
                for e in range(8):
                    hot = (i, e) in ((1, 2), (3, 5))
                    f.rect(x + 13 + (e % 2) * 24, top + (e // 2) * 24, 20, 20,
                           "f-cell hot" if hot else "f-cell")
        if k == 1:
            for i in range(3):
                y = top + (2 * i + 2) * rh
                f.rect(xs[i] + 75, y - 12, 14, 8, "f-cell hot")
                f.wire([(xs[i] + 70, y), (xs[i + 1] - 1, y)])
        if k == 2:
            y = top + rows * rh + 9
            f.wire([(xs[0] + 35, y), (xs[3] + 35, y)], arrow=False)
            for x in xs:
                f.rect(x + 28, y - 4, 14, 8, "f-cell hot")
        f.text(x0, y0 + 194, what, "f-lbl small")
        f.text(x0, y0 + 212, cost, "f-lbl small mute")
    return f


# ---------------------------------------------------------------- the split MLP, to scale

def split_mlp() -> Fig:
    """The MLP of one layer on two GPUs: each holds half the hidden units and makes a part."""
    f = Fig(760, 452, "One MLP split across two GPUs")
    d, hid = 48, 144  # D and the hidden width, drawn 1 to 3 as in the real model
    for g in (0, 1):
        y0 = 16 + g * 212
        yc = y0 + 104
        f.rect(14, y0, 560, 196, "f-panel")
        f.text(26, y0 + 20, f"GPU {g}", "f-lbl head")
        # x, the same on both
        f.rect(36, yc - 6, d, 12, "f-cell")
        _edges(f, 36, yc - 6, d, 12, "D", "1")
        f.tag(36 + d / 2, yc - 32, "x", "middle")
        f.text(36 + d / 2, yc + 22, "D", "f-dim dD", "middle")
        f.wire([(36 + d, yc), (118, yc)])
        # first matrix: D tall, hidden wide; this GPU owns half the columns
        f.rect(120, yc - d / 2, hid, d, "f-chip ghost")
        f.rect(120 + g * hid / 2, yc - d / 2, hid / 2, d, "f-cell")
        _edges(f, 120 + g * hid / 2, yc - d / 2, hid / 2, d, None, "D")
        f.tag(120 + hid / 2, yc - d / 2 - 26, "W_up", "middle")
        _mixed(f, 120 + g * hid / 2 + hid / 4, yc + d / 2 + 18,
               [("F / ", "f-lbl small"), ("G", "f-dim dG")], "middle")
        f.wire([(120 + hid, yc), (298, yc)])
        # hidden activations: only this GPU's half exists
        f.rect(300, yc - 6, hid / 2, 12, "f-cell")
        _edges(f, 300, yc - 6, hid / 2, 12, None, "1")
        f.tag(300 + hid / 4, yc - 32, "hidden", "middle")
        _mixed(f, 300 + hid / 4, yc + 24, [("F / ", "f-lbl small"), ("G", "f-dim dG")], "middle")
        f.wire([(300 + hid / 2, yc), (408, yc)])
        # second matrix: hidden tall, D wide; this GPU owns half the rows
        f.rect(410, yc - hid / 2, d, hid, "f-chip ghost")
        f.rect(410, yc - hid / 2 + g * hid / 2, d, hid / 2, "f-cell")
        _edges(f, 410, yc - hid / 2 + g * hid / 2, d, hid / 2, "D", None)
        f.tag(410 + d + 8, yc - hid / 2 + 2, "W_down")
        f.wire([(410 + d, yc), (498, yc)])
        # this GPU's part of the answer: full width, and it is what travels
        f.rect(500, yc - 6, d, 12, "f-cell hot")
        _edges(f, 500, yc - 6, d, 12, "D", "1")
        f.tag(500 + d / 2, yc - 32, f"part {g}", "middle")
        f.text(500 + d / 2, yc + 22, "D", "f-dim dD", "middle")
    f.wire([(548, 120), (606, 120), (606, 208)])
    f.wire([(548, 332), (606, 332), (606, 244)])
    f.op(664, 226, "all-reduce: add", 150)
    f.text(624, 266, "part 0 + part 1", "f-lbl small")
    f.text(624, 284, "now on both GPUs", "f-lbl small mute")
    return f


# ---------------------------------------------------------------- animation: one layer, split

def _tp_frame(step: int) -> Fig:
    f = Fig(736, 318, "One layer of a model whose matrices are split across four GPUs")
    w, gap, x0 = 160, 16, 16
    xs = [x0 + i * (w + gap) for i in range(4)]
    y_x, y_att, y_p1, y_mlp, y_p2 = 60, 88, 148, 184, 244
    for i, x in enumerate(xs):
        f.rect(x, 30, w, 250, "f-box soft")
        f.text(x + w / 2, 22, f"GPU {i}", "f-lbl", "middle")
    for y, on in ((y_p1, step == 2), (y_p2, step == 5)):  # the links, lit while parts travel
        f.line(xs[0] + w / 2, y + 6, xs[3] + w / 2, y + 6, "f-axis" if on else "f-rule")
    for i, x in enumerate(xs):
        cx = x + w / 2
        f.rect(cx - 48, y_x, 96, 12, "f-cell cached" if step == 3 else "f-cell")
        f.text(cx, y_x - 6, "x", "f-mono", "middle")
        f.rect(cx - 70, y_att, 140, 34, "f-box" if step >= 1 else "f-chip ghost")
        f.text(cx, y_att + 21, f"heads {4 * i} to {4 * i + 3}", "f-lbl small", "middle")
        f.rect(cx - 70, y_mlp, 140, 34, "f-box" if step >= 4 else "f-chip ghost")
        f.text(cx, y_mlp + 21, "its slice of the MLP", "f-lbl small", "middle")
        for y, made, moving, summed in ((y_p1, step >= 1, step == 2, step >= 3),
                                        (y_p2, step >= 4, step == 5, False)):
            cls = "f-cell hot" if moving else "f-cell cached" if summed else "f-cell"
            f.rect(cx - 48, y, 96, 12, cls if made else "f-chip ghost")
            f.text(cx, y - 6, "sum" if summed else "part" if made else "", "f-mono", "middle")
    f.swatch(16, 306, "f-cell hot", "travelling between GPUs")
    f.swatch(250, 306, "f-cell cached", "the same on every GPU after the all-reduce")
    return f


TP_CAPTIONS = [
    "Every GPU starts the layer holding the same vector x for the new token.",
    "Each GPU runs only its own attention heads on x. The result is a part of the answer.",
    "All-reduce: the four parts cross the links and are added together.",
    "Every GPU now holds the same sum and adds it to its copy of x.",
    "Each GPU runs its slice of the MLP on the new x. Again each one has only a part.",
    "A second all-reduce. Two per layer, in every layer, for every token.",
]


# ---------------------------------------------------------------- animation: layers in sequence

def _hop_frame(step: int) -> Fig:
    f = Fig(736, 236, "A token passing through a model whose layers are split across four GPUs")
    w, gap, x0 = 160, 16, 16
    xs = [x0 + i * (w + gap) for i in range(4)]
    where = (0, 1, 2, 3, 0)[step]
    for i, x in enumerate(xs):
        busy = i == where
        f.rect(x, 30, w, 150, "f-box" if busy else "f-box soft")
        f.text(x + w / 2, 22, f"GPU {i}", "f-lbl", "middle")
        for r in range(2):
            f.rect(x + 32, 76 + r * 26, 96, 22, "f-cell")
            f.text(x + 80, 92 + r * 26, f"layer {2 * i + r}", "f-lbl small", "middle")
        if i == 0:
            f.text(x + 80, 164, "output matrix", "f-lbl small", "middle")
            f.rect(x + 32, 148, 96, 22, "f-chip ghost")
        f.rect(x + 32, 44, 96, 12, "f-cell hot" if busy else "f-chip ghost")
        f.text(x + w / 2, 200, "working" if busy else "waiting", "f-lbl small mute" if not busy
               else "f-lbl small", "middle")
        if i < 3:
            f.wire([(x + w, 50), (x + w + gap - 1, 50)])
    f.wire([(xs[3] + w - 16, 180), (xs[3] + w - 16, 222), (xs[0] + 16, 222), (xs[0] + 16, 181)])
    return f


HOP_CAPTIONS = [
    "The new token's vector starts on GPU 0, which runs the first layers. The others wait.",
    "One hop: the vector, a few kilobytes, moves to GPU 1. Now GPU 0 waits.",
    "Another hop. At any moment exactly one GPU is doing arithmetic for this token.",
    "The last layers run on GPU 3.",
    "The finished vector returns to GPU 0, which holds the output matrix and picks the token.",
]


# ---------------------------------------------------------------- where the cache lives

def cache_home(tp: dict) -> Fig:
    """The KV cache of one conversation as a block, L layers tall and H_kv heads wide, and how
    each scheme cuts it across four GPUs."""
    f = Fig(760, 270, "Where the KV cache of one conversation lives under each scheme")
    side, n = 112, 8
    kb = tp["cache_bytes_per_token"] / 1024
    views = [(40, "Replicas", "all of it on the one GPU", "that serves this conversation", None),
             (290, "Layers in sequence", "each GPU keeps the cache", "of its own layers", "rows"),
             (540, "Matrices split", "each GPU keeps the cache", "of its own heads", "cols")]
    for x, title, l1, l2, cut in views:
        y = 56
        f.text(x, 22, title, "f-lbl head")
        for r in range(n):
            for c in range(n):
                part = r // 2 if cut == "rows" else c // 2 if cut == "cols" else 0
                f.rect(x + c * side / n, y + r * side / n, side / n, side / n,
                       "f-cell cached" if part % 2 == 0 else "f-cell")
        _edges(f, x, y, side, side, "H", "L")
        f.text(x - 9, y + side / 2 + 5, "L", "f-dim dL", "end")
        _mixed(f, x + side / 2, y - 8, [("H", "f-dim dH"), ("kv", "f-lbl small")], "middle")
        for g in range(4):
            if cut == "rows":
                f.text(x + side + 8, y + g * side / 4 + 18, f"GPU {g}", "f-tick")
            elif cut == "cols":
                f.text(x + g * side / 4 + side / 8, y + side + 14, f"{g}", "f-tick", "middle")
        if cut == "cols":
            f.text(x + side + 8, y + side + 14, "GPU", "f-tick")
        f.text(x, y + side + 40, l1, "f-lbl small")
        f.text(x, y + side + 58, l2, "f-lbl small")
    f.text(40, 258, f"Uncut, this model's cache is {kb:.0f} KB for every token of the conversation.",
           "f-lbl small mute")
    return f


# ---------------------------------------------------------------- experts

def experts(r: dict) -> Fig:
    """64 experts on 8 GPUs. Marigold: the experts one token visits. Below: visits at batch 64."""
    f = Fig(760, 250, "Which experts one token visits, and how the visits of 64 tokens spread")
    one = next(row for row in r["rows"] if row["batch"] == 1)
    many = next(row for row in r["rows"] if row["batch"] == 64)
    chosen = set(one["chosen"][0])
    per = r["experts"] // r["gpus"]
    for g in range(r["gpus"]):
        x = 18 + g * 92
        f.rect(x, 34, 80, 132, "f-box soft")
        f.text(x + 40, 26, f"GPU {g}", "f-lbl small", "middle")
        for e in range(per):
            hot = g * per + e in chosen
            f.rect(x + 12 + (e % 2) * 30, 44 + (e // 2) * 30, 26, 26, "f-cell hot" if hot else "f-cell")
        f.text(x + 40, 186, f"{many['load'][g]}", "f-lbl head", "middle")
    f.text(18, 216, f"Squares are experts. Marigold: the {r['k']} experts chosen for one token.",
           "f-lbl small mute")
    f.text(18, 236, "The number under each GPU is the visits it receives in one step of 64 tokens.",
           "f-lbl small mute")
    return f


# ---------------------------------------------------------------- collected for the build

def _tp(result, n):
    return result("a100", CH, f"04_tensor_parallel_g{n}")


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


def decode_chart(batches, tp) -> Fig:
    """Step time by batch, 1 GPU against 8. The end labels are placed here: the upper one to
    the left of its last point, where the line has already fallen away, and the lower one
    under its line."""
    one = [r["step_ms"] for r in tp[1]["rows"]]
    eight = [r["step_ms"] for r in tp[8]["rows"]]
    f = charts.line_chart(
        "Time of one decode step on 1 GPU and split across 8, by batch size", batches,
        [("1 GPU", one, "a"), ("split across 8", eight, "b")],
        "ms per decode step", "sequences decoded together", end_labels=False)
    ymax = charts.nice_max(max(one + eight))
    _, (_, x1, y0, y1) = charts._frame("", "", "", 1)
    x = x1 - 30  # the last point of a line chart
    f.text(x - 14, y0 - (y0 - y1) * one[-1] / ymax + 2, f"1 GPU: {one[-1]:.0f} ms",
           "f-tick strong", "end")
    f.text(x + 10, y0 - (y0 - y1) * eight[-1] / ymax + 22, f"split across 8: {eight[-1]:.0f} ms",
           "f-tick strong", "end")
    return f


def figures(result) -> dict:
    rep = result("a100", CH, "02_replicas")["rows"]
    tp = {n: _tp(result, n) for n in COUNTS}
    batches = [str(r["batch"]) for r in tp[1]["rows"]]
    return {
        "c12_four_ways": four_ways(),
        "c12_split_mlp": split_mlp(),
        "c12_cache_home": cache_home(tp[1]),
        "c12_experts": experts(result("a100", CH, "05_expert_placement")),
        "c12_replicas": _bars(
            "Tokens per second from 1, 2, 4 and 8 replicas", [str(r["replicas"]) for r in rep],
            [r["tokens_per_s"] for r in rep], "tokens/s, all replicas", "replicas, one per GPU"),
        "c12_tp_decode": decode_chart(batches, tp),
        "c12_tp_prefill": _bars(
            "Prefill time by number of GPUs the matrices are split across",
            [str(n) for n in COUNTS], [tp[n]["prefill_ms"] for n in COUNTS],
            "ms to prefill", "GPUs the matrices are split across"),
        "c12_tp_flow": flow("One pass of the model on each GPU", [
            ("Attention, my heads only", "a part of the layer's answer"),
            ("All-reduce", "add the parts of all GPUs"),
            ("MLP, my hidden units only", "again a part"),
            ("All-reduce", "add the parts of all GPUs"),
            ("Pick the token", "GPU 0 decides and tells the rest")], loop=(1, 4)),
    }


def animations(result) -> dict:
    return {
        "c12_tp_layer": [(_tp_frame(i), TP_CAPTIONS[i]) for i in range(6)],
        "c12_hops": [(_hop_frame(i), HOP_CAPTIONS[i]) for i in range(5)],
    }


PANELS = {
    "c12_tp_step": ("c12_tp_flow", f"{RUN}/04_tensor_parallel.py", "forward_split",
                    {1: ['w["norm1"]', "# only my heads", "attention("], 2: ["dist.all_reduce(a)", "x = x + a"],
                     3: ['w["norm2"]', "m = mlp("], 4: ["dist.all_reduce(m)", "x = x + m"],
                     5: ['shared["norm"]', "logits", "next_id", "# GPU 0"]}, "code-wide"),
}

LISTINGS = {
    "c12_forward": (f"{RUN}/model.py", "forward"),
    "c12_take_shard": (f"{RUN}/model.py", "take_shard"),
    "c12_layer_split": (f"{RUN}/03_layer_split.py", "forward"),
    "c12_moe_layer": (f"{RUN}/moe.py", "moe_layer"),
}

OUTPUTS = {
    "c12_one_gpu": ("a100", CH, "01_one_gpu"),
    "c12_replicas": ("a100", CH, "02_replicas"),
    "c12_layer_split": ("a100", CH, "03_layer_split"),
    "c12_tp_g1": ("a100", CH, "04_tensor_parallel_g1", None,
                  f"uv run torchrun --nproc_per_node=1 {RUN}/04_tensor_parallel.py"),
    "c12_tp_g8": ("a100", CH, "04_tensor_parallel_g8", None,
                  f"uv run torchrun --nproc_per_node=8 {RUN}/04_tensor_parallel.py"),
    "c12_experts": ("a100", CH, "05_expert_placement"),
    "c12_spark_tp": ("spark", CH, "04_tensor_parallel_g2", None,
                     f"uv run torchrun --nproc_per_node=2 {RUN}/04_tensor_parallel.py"),
}


def ms(v: float) -> str:
    return f"{v:.0f}" if v >= 100 else f"{v:.1f}"


def variables(result) -> dict:
    one = result("a100", CH, "01_one_gpu")
    spark = result("spark", CH, "01_one_gpu")
    rep = {r["replicas"]: r for r in result("a100", CH, "02_replicas")["rows"]}
    split = result("a100", CH, "03_layer_split")
    stages = {r["stages"]: r for r in split["rows"]}
    tp = {n: _tp(result, n) for n in COUNTS}
    moe = result("a100", CH, "05_expert_placement")
    v: dict = {"same_tokens": one["same_tokens"], "steps": one["steps"],
               "context": one["context"],
               "weights_gb": f"{one['weights_bytes'] / 2**30:.1f}",
               "one": {f"b{r['batch']}": {"ms": ms(r["step_ms"]), "tps": f"{r['tokens_per_s']:,.0f}"}
                       for r in one["rows"]},
               "spark": {f"b{r['batch']}": {"ms": ms(r["step_ms"]),
                                             "tps": f"{r['tokens_per_s']:,.0f}"}
                         for r in spark["rows"]}}
    top = max(rep)
    v["rep"] = {"batch": result("a100", CH, "02_replicas")["batch"], "top": top,
                **{f"r{n}": {"fast": ms(r["fastest_ms"]), "slow": ms(r["slowest_ms"]),
                             "tps": f"{r['tokens_per_s']:,.0f}"} for n, r in rep.items()},
                "gain": f"{rep[top]['tokens_per_s'] / rep[1]['tokens_per_s']:.1f}"}
    last = max(stages)
    v["split"] = {"layers": split["layers"], "hop_bytes": f"{stages[last]['hop_bytes']:,}",
                  "hop_kb": f"{stages[last]['hop_bytes'] / 1024:.0f}", "last": last,
                  "copy_us": f"{split['copy_small_ms'] * 1000:.0f}",
                  "copy_gb_ms": f"{split['copy_gb_ms']:.1f}",
                  "link_gbs": f"{1000 / split['copy_gb_ms']:.0f}",
                  **{f"s{n}": {"b1": ms(r["step_ms_b1"]), "b64": ms(r["step_ms_b64"]),
                               "gb": f"{r['max_weights_bytes'] / 2**30:.2f}", "hops": r["hops"]}
                     for n, r in stages.items()},
                  "extra_ms": f"{stages[last]['step_ms_b1'] - stages[1]['step_ms_b1']:.1f}",
                  "per_hop_us": f"{(stages[last]['step_ms_b1'] - stages[1]['step_ms_b1']) / stages[last]['hops'] * 1000:.0f}"}
    v["tp"] = {"all_reduces": tp[1]["all_reduces"], "prefill_tokens": f"{tp[1]['prefill_tokens']:,}"}
    for n in COUNTS:
        r = tp[n]
        v["tp"][f"g{n}"] = {
            "prefill": ms(r["prefill_ms"]), "floor": f"{r['floor_ms']:.1f}",
            # the same step with the all-reduces switched off, and what they cost in place
            "alone": ms(r["no_reduce_ms"]),
            "reduce_cost": f"{r['rows'][0]['step_ms'] - r['no_reduce_ms']:.1f}",
            "reduce_cost_us": f"{(r['rows'][0]['step_ms'] - r['no_reduce_ms']) / r['all_reduces'] * 1000:.0f}",
            "per_reduce_us": f"{r['floor_ms'] / r['all_reduces'] * 1000:.0f}",
            "gap": f"{r['gap']:.2f}", "weights_gb": f"{r['layer_weights_bytes'] / 2**30:.2f}",
            "cache_kb": f"{r['cache_bytes_per_token'] / 1024:.0f}",
            "prefill_gain": f"{tp[1]['prefill_ms'] / r['prefill_ms']:.1f}",
            **{f"b{row['batch']}": {"ms": ms(row["step_ms"]), "tps": f"{row['tokens_per_s']:,.0f}",
                                    "gain": f"{base['step_ms'] / row['step_ms']:.1f}"}
               for row, base in zip(r["rows"], tp[1]["rows"], strict=True)}}
    b1 = tp[8]["rows"][0]["step_ms"] - tp[1]["rows"][0]["step_ms"]
    v["tp"]["b1_extra_ms"] = f"{b1:.1f}"
    v["tp"]["b1_extra_pct"] = f"{b1 / tp[1]['rows'][0]['step_ms'] * 100:.0f}"
    v["tp"]["bytes_per_token_kb"] = f"{tp[1]['all_reduces'] * stages[last]['hop_bytes'] / 1024:.0f}"
    v["tp"]["prefill_mb"] = f"{tp[1]['prefill_tokens'] * stages[last]['hop_bytes'] / 2**20:.0f}"
    rows = {r["batch"]: r for r in moe["rows"]}
    v["moe"] = {"experts": moe["experts"], "k": moe["k"], "gpus": moe["gpus"],
                "expert_mb": f"{moe['expert_bytes'] / 2**20:.0f}",
                "all_gb": f"{moe['experts'] * moe['expert_bytes'] / 2**30:.1f}",
                "share_gb": f"{moe['experts'] // moe['gpus'] * moe['expert_bytes'] / 2**30:.2f}",
                "idle_b1": rows[1]["idle_gpus"], "busy_b1": moe["gpus"] - rows[1]["idle_gpus"],
                "max64": max(rows[64]["load"]), "min64": min(rows[64]["load"]),
                "away64": f"{rows[64]['away_per_token']:.1f}",
                **{f"t{t['batch']}": {"one": ms(t["one_gpu_ms"]), "spread": ms(t["spread_ms"])}
                   for t in moe.get("timing", [])}}
    return {"c12": v}
