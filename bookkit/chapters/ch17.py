"""Chapter 17, less overhead per step: figures, the animation, code panels, outputs, numbers."""

from __future__ import annotations

from bookkit import charts
from bookkit.figures import flow
from bookkit.svg import ROW, Fig

CH = "17-less-overhead-per-step"
CODE = f"code/{CH}"
MAIN, OTHER = "spark", "a100"
NAMES = {"spark": "DGX Spark", "a100": "A100 server"}


def ms(v: float) -> str:
    return f"{v:.0f}" if v >= 100 else f"{v:.1f}" if v >= 1 else f"{v:.2f}"


def times(v: float) -> str:
    return f"{v:.0f}" if v >= 10 else f"{v:.1f}"


# ---------------------------------------------------------------- diagrams


def fuse_fig(norm_eager: int, norm_compiled: int) -> Fig:
    """A normalisation as a row of kernels, each paying the same launch cost, and fused."""
    ops = ["float", "square", "mean", "+ eps", "rsqrt", "* scale", "bf16", "* weight"]
    launch, work, x0 = 46, 18, 24
    f = Fig(720, 250, "A normalisation as separate kernels and as one fused kernel")
    f.tag(x0, 8, f"line by line: {norm_eager} kernels")
    y = 40
    for i, name in enumerate(ops):
        x = x0 + i * (launch + work)
        f.rect(x, y, launch, 34, "f-cell hot")
        f.rect(x + launch, y, work, 34, "f-box")
        f.text(x + (launch + work) / 2, y + 52, name, "f-tick", "middle")
    end = x0 + len(ops) * (launch + work)
    f.text(end + 12, y + 22, "time", "f-lbl small mute")
    f.wire([(end + 46, y + 17), (end + 86, y + 17)])

    y2 = 148
    kernel = "kernel" if norm_compiled == 1 else "kernels"
    f.tag(x0, y2 - 32, f"compiled: {norm_compiled} {kernel}")
    f.rect(x0, y2, launch, 34, "f-cell hot")
    f.rect(x0 + launch, y2, work * len(ops), 34, "f-box")
    f.text(x0 + launch + work * len(ops) / 2, y2 + 52, "all eight steps, in one program",
           "f-tick", "middle")
    f.swatch(x0, 234, "f-cell hot", "launching a kernel: the same cost every time")
    f.swatch(x0 + 360, 234, "f-box", "the arithmetic itself")
    return f


def cache_fig() -> Fig:
    """A cache that grows is a new tensor each step. A cache of fixed slots never moves."""
    f = Fig(750, 268, "A growing cache and a cache of fixed slots")
    f.tag(20, 8, "the library: a longer tensor every step")
    for i, rows in enumerate((5, 6, 7)):
        x = 34 + i * 128
        f.tensor(x, 62, "d", "S", f"K, step {i + 1}", rows=rows, cached=rows - 1)
        f.rect(x + 1.5, 62 + (rows - 1) * ROW + 1, 93, ROW - 2, "f-cell hot")
        if i < 2:
            f.wire([(x + 99, 68), (x + 126, 68)])
    f.text(34, 196, "each step copies the old rows into a new,", "f-lbl small mute")
    f.text(34, 214, "larger tensor at a new address", "f-lbl small mute")

    f.line(412, 10, 412, 258, "f-rule")
    f.tag(430, 8, "this chapter: S_max slots, allocated once")
    x, y, rows, filled = 458, 62, 12, 6
    f.tensor(x, y, "d", "S", "K", rows=rows, cached=filled)
    f.rect(x + 1.5, y + filled * ROW + 1, 93, ROW - 2, "f-cell hot")
    for r in range(filled + 1, rows):
        f.rect(x + 1.5, y + r * ROW + 1, 93, ROW - 2, "f-cell mask")
    f.text(x + 108, y + 40, "filled by earlier steps", "f-lbl small")
    f.text(x + 108, y + filled * ROW + 10, "written at pos, this step", "f-lbl small")
    f.text(x + 108, y + 118, "empty: hidden by the mask", "f-lbl small mute")
    f.text(430, 252, "one tensor at one address, on every step", "f-lbl small mute")
    return f


STEP_FLOW = flow("One decode step on shapes that never change", [
    ("Look up the new token", "and the angle of its position"),
    ("Project and rotate", "q, k and v for this token only"),
    ("Write k and v into slot pos", "in place: the cache does not grow"),
    ("Attend over all S_max slots", "a mask hides the empty ones"),
    ("Feed-forward", "then on to the next layer"),
    ("Scores for the next token", "after the last layer")], loop=(2, 5))


# ---------------------------------------------------------------- the race


N_SHOWN = 12  # blocks drawn for the kernels of one step; the real count is in the caption


def _race(m: dict) -> dict:
    """Times of the plain step and of the replay, as drawn. m has eager_ms, eager_queued_ms,
    replay_ms and replay_queued_ms."""
    a = m["eager_queued_ms"] / N_SHOWN  # Python needs this long to hand over one block
    g = (m["eager_ms"] - a) / N_SHOWN  # the GPU's time for one block, if it never waits
    if g < a:  # the GPU finishes each block before Python brings the next
        g = max(m["eager_ms"] - m["eager_queued_ms"], 0.004 * m["eager_ms"])
    kernels, end = [], 0.0
    for k in range(N_SHOWN):
        start = max((k + 1) * a, end)
        end = start + g
        kernels.append((start, end))
    return {"a": a, "kernels": kernels}


def race_frame(m: dict, t: float, label: str) -> Fig:
    """Both ways of running a step on one clock, as far as time t (in ms)."""
    f = Fig(720, 306, label)
    x0, room = 104, 590
    span = m["eager_ms"]

    def px(v):
        return x0 + room * v / span

    def lane(y, name):
        f.text(x0 - 10, y + 16, name, "f-lbl small", "end")
        f.rect(x0, y, room, 22, "f-cell")

    race = _race(m)
    f.tag(14, 8, "one launch for every kernel")
    lane(40, "Python")
    lane(66, "GPU")
    for k, (start, end) in enumerate(race["kernels"]):
        la, lb = k * race["a"], (k + 1) * race["a"]
        if la < t:
            f.rect(px(la), 40, px(min(lb, t)) - px(la), 22, "f-cell hot")
        if start < t:
            f.rect(px(start), 66, max(1.2, px(min(end, t)) - px(start)), 22, "f-bar ink")
    done = t >= span
    f.text(x0, 106, "token 1 is written" if done else "still on token 1", "f-lbl small mute")

    f.tag(14, 132, "one launch for the whole recording")
    lane(164, "Python")
    lane(190, "GPU")
    r, q = m["replay_ms"], max(m["replay_queued_ms"], 0.004 * span)
    written = 0
    for j in range(int(span / r) + 1):
        if j * r >= t:
            break
        f.rect(px(j * r), 164, max(1.5, px(min(j * r + q, t)) - px(j * r)), 22, "f-cell hot")
        if j * r + q < t:
            end = min((j + 1) * r, t, span)
            f.rect(px(j * r + q), 190, px(end) - px(j * r + q), 22, "f-bar ink")
        if (j + 1) * r <= t and (j + 1) * r <= span:
            written += 1
            f.line(px((j + 1) * r), 160, px((j + 1) * r), 216, "f-axis")
    f.text(x0, 230, f"tokens written: {written}", "f-lbl small mute")

    f.line(x0, 258, x0 + room, 258, "f-axis")
    for i in range(5):
        v = span * i / 4
        f.line(px(v), 254, px(v), 262, "f-axis")
        f.text(px(v), 278, f"{v:.1f}".removesuffix(".0"), "f-tick", "middle")
    f.text(x0 + room, 298, "milliseconds", "f-tick", "end")
    f.swatch(x0, 296, "f-cell hot", "Python launching")
    f.swatch(x0 + 170, 296, "f-bar ink", "GPU working")
    if 0 < t < span:
        for top in (36, 160):  # the clock hand, on the lanes only
            f.line(px(t), top, px(t), top + 56, "f-series b")
    return f


def _race_numbers(result, machine: str) -> dict:
    step = result(machine, CH, "02_static_step")["static"]
    g = result(machine, CH, "04_cuda_graph")
    return {"eager_ms": g["eager_ms"],
            "eager_queued_ms": g["eager_ms"] * step["queued_ms"] / step["step_ms"],
            "replay_ms": g["replay_ms"], "replay_queued_ms": g["queued_ms"]}


# ---------------------------------------------------------------- charts


def _legend(f: Fig, items: list[tuple[str, str, str]], right: float, y: float = 16) -> None:
    x = right
    for name, cls, dash in reversed(items):
        w = 6.9 * len(name)
        f.text(x, y, name, "f-tick strong", "end")
        f.o.append(f'<line x1="{x - w - 28:g}" y1="{y - 4:g}" x2="{x - w - 6:g}" y2="{y - 4:g}" '
                   f'class="f-series {cls}"{dash}/>')
        x -= w + 46


def batch_chart(rows: list[dict], where: str) -> Fig:
    """Step time against batch size for the four versions of the step."""
    dash = ' style="stroke-dasharray:7 5"'
    series = [("plain", "eager_ms", "a", ""), ("compiled", "compiled_ms", "a", dash),
              ("recorded", "graph_ms", "b", dash), ("compiled, recorded", "both_ms", "b", "")]
    ymax = charts.nice_max(max(r[key] for r in rows for _, key, _, _ in series))
    f, (x0, x1, y0, y1) = charts._frame(f"Decode step time against batch size on the {where}",
                                        "ms for one step", "sequences in the batch", ymax)
    xs = [x0 + 30 + i * (x1 - x0 - 60) / (len(rows) - 1) for i in range(len(rows))]
    for x, r in zip(xs, rows, strict=True):
        f.text(x, y0 + 18, r["batch"], "f-tick", "middle")
    for _, key, cls, dash in series:
        ys = [y0 - (y0 - y1) * r[key] / ymax for r in rows]
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys, strict=True))
        f.o.append(f'<polyline points="{pts}" class="f-series {cls}"{dash}/>')
        for x, y in zip(xs, ys, strict=True):
            f.o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" class="f-dot {cls}"/>')
    _legend(f, [(name, cls, dash) for name, _, cls, dash in series], x1)
    return f


def _ladder_rows(result, machine: str) -> list[tuple[str, float]]:
    one = result(machine, CH, "05_batch_sweep")["rows"][0]  # all four in one process, B = 1
    return [("the plain step", one["eager_ms"]), ("compiled", one["compiled_ms"]),
            ("recorded", one["graph_ms"]), ("compiled, then recorded", one["both_ms"])]


def ladder(result) -> Fig:
    """Every version of the step on both machines, on one scale."""
    groups = [(NAMES[m], _ladder_rows(result, m)) for m in (MAIN, OTHER)]
    top = max(v for _, rows in groups for _, v in rows)
    bar_h, gap, name_w, x0 = 22, 8, 226, 236
    n = len(groups[0][1])
    block = 30 + n * (bar_h + gap) + 10
    f = Fig(720, len(groups) * block + 4, "One decode step, four ways, on two machines")
    room = 720 - x0 - 92
    for gi, (name, rows) in enumerate(groups):
        y = gi * block + 6
        f.tag(12, y, name)
        best = min(v for _, v in rows)
        for i, (label, v) in enumerate(rows):
            by = y + 30 + i * (bar_h + gap)
            f.text(name_w, by + 16, label, "f-lbl small", "end")
            f.rect(x0, by, max(1.5, room * v / top), bar_h, "f-bar" if v == best else "f-bar ink")
            f.text(x0 + max(1.5, room * v / top) + 8, by + 16, f"{ms(v)} ms", "f-tick strong")
    return f


def _bars(label, xlabels, values, texts, ylabel, xlabel):
    ymax = charts.nice_max(max(values))
    f, (x0, x1, y0, y1) = charts._frame(label, ylabel, xlabel, ymax)
    slot = (x1 - x0) / len(values)
    for i, (lab, v, text) in enumerate(zip(xlabels, values, texts, strict=True)):
        bh = max(1.5, (y0 - y1) * v / ymax)
        bx = x0 + i * slot + slot * 0.22
        f.rect(bx, y0 - bh, slot * 0.56, bh, "f-bar")
        f.text(bx + slot * 0.28, y0 - bh - 7, text, "f-tick strong", "middle")
        f.text(bx + slot * 0.28, y0 + 18, lab, "f-tick", "middle")
    return f


def secs(v: float) -> str:
    return f"{v:.0f}" if v >= 10 else f"{v:.1f}" if v >= 1 else f"{v:.2f}"


def figures(result) -> dict:
    fus = result(MAIN, CH, "01_fusion")
    comp = result(MAIN, CH, "03_compile")
    graph = result(MAIN, CH, "04_cuda_graph")
    shapes = result(MAIN, CH, "06_shape_change")
    race_main = _race_numbers(result, MAIN)
    warm = [graph["capture_ms"] / 1000, comp["cached_first_call_s"],
            comp["default"]["first_calls_s"][0]]
    return {
        "c17_fuse": fuse_fig(fus["norm_eager"]["kernels"], fus["norm_compiled"]["kernels"]),
        "c17_cache": cache_fig(),
        "c17_step_flow": STEP_FLOW,
        "c17_ladder": ladder(result),
        "c17_race_spark": race_frame(race_main, race_main["eager_ms"],
                                     "The plain step and the replayed step on the DGX Spark"),
        "c17_batch": batch_chart(result(MAIN, CH, "05_batch_sweep")["rows"], NAMES[MAIN]),
        "c17_batch_a100": batch_chart(result(OTHER, CH, "05_batch_sweep")["rows"], NAMES[OTHER]),
        "c17_warm": _bars("Seconds of preparation before the first fast step",
                          ["record the step", "compile, work on disk", "compile, from nothing"],
                          warm, [f"{secs(v)} s" for v in warm], "seconds, once",
                          "how the step was prepared"),
        "c17_shapes": _bars("Time of the first call after each change of shape",
                            [str(r["s_max"]) for r in shapes["rows"]],
                            [r["first_s"] for r in shapes["rows"]],
                            [f"{secs(r['first_s'])} s" for r in shapes["rows"]],
                            "seconds for the first call", "slots in the cache handed to the step"),
    }


def animations(result) -> dict:
    m = _race_numbers(result, OTHER)  # the machine on which the GPU waits for Python
    span, r = m["eager_ms"], m["replay_ms"]
    n = int(span / r)
    frames = [(race_frame(m, 0, "Two ways to run a decode step, at the start"),
               "Both start on the same token at the same moment.")]
    marks = [r * 0.5, r] + [span * k / 4 for k in (2, 3)] + [span]
    marks = sorted({round(t, 4) for t in marks if t <= span})
    for t in marks:
        if t < r - 1e-3:
            cap = ("Above, Python hands the GPU one kernel at a time. Below, one call has "
                   "launched the whole step.")
        elif abs(t - r) < 1e-3:
            cap = f"After {ms(r)} ms the replayed step has written its token and starts the next."
        elif t < span:
            cap = (f"At {ms(t)} ms the plain step is still on its first token. The recording "
                   f"has written {int(t / r)}.")
        else:
            cap = (f"The plain step finishes after {ms(span)} ms. In that time the recording "
                   f"wrote {n} token{'s' if n != 1 else ''}.")
        frames.append((race_frame(m, t, f"The two steps after {ms(t)} ms"), cap))
    return {"c17_race": frames}


PANELS = {
    "c17_step": ("c17_step_flow", f"{CODE}/static_step.py", "decode_step",
                 {1: ["embed_tokens", "cos[pos]"],
                  2: ["layer.input_layernorm", "q_proj", "k_proj", "v_proj", "rotate("],
                  3: ["index_copy_", "# Write the new row"],
                  4: ["# Query heads", "q.view(B, H_kv", "scaled_dot_product_attention", "o_proj"],
                  5: ["post_attention_layernorm", "F.silu", "down_proj"],
                  6: ["model.model.norm", "lm_head"]}, "code-wide"),
}

LISTINGS = {
    "c17_rms_norm": (f"{CODE}/static_step.py", "rms_norm"),
    "c17_attention_by_hand": (f"{CODE}/01_fusion.py", "attention_by_hand"),
    "c17_capture": (f"{CODE}/04_cuda_graph.py", ("# Record.", "graph_tokens.append")),
    "c17_new_cache": (f"{CODE}/static_step.py", "new_cache"),
}

OUTPUTS = {
    "c17_fusion": (MAIN, CH, "01_fusion"),
    "c17_static": (MAIN, CH, "02_static_step"),
    "c17_compile": (MAIN, CH, "03_compile"),
    "c17_compile_a100": (OTHER, CH, "03_compile"),
    "c17_graph": (MAIN, CH, "04_cuda_graph"),
    "c17_graph_a100": (OTHER, CH, "04_cuda_graph"),
    "c17_batch": (MAIN, CH, "05_batch_sweep"),
    "c17_shapes": (MAIN, CH, "06_shape_change"),
    "c17_layout": (MAIN, CH, "07_cache_layout"),
    "c17_layout_a100": (OTHER, CH, "07_cache_layout"),
}


def _machine(result, machine: str) -> dict:
    fus = result(machine, CH, "01_fusion")
    step = result(machine, CH, "02_static_step")
    comp = result(machine, CH, "03_compile")
    graph = result(machine, CH, "04_cuda_graph")
    batch = {r["batch"]: r for r in result(machine, CH, "05_batch_sweep")["rows"]}
    shapes = result(machine, CH, "06_shape_change")
    lay = result(machine, CH, "07_cache_layout")
    lib, static = step["library"], step["static"]
    v = {
        "context": step["context"], "s_max": step["s_max"], "steps": step["steps"],
        "same_tokens": step["same_tokens"], "max_gap": f"{step['max_gap']:.2f}",
        "lib_ms": ms(lib["step_ms"]), "lib_kernels": f"{lib['kernels']:,}",
        "lib_queued_ms": ms(lib["queued_ms"]),
        "lib_queued_share": f"{lib['queued_ms'] / lib['step_ms'] * 100:.0f}",
        "lib_us_per_kernel": f"{lib['queued_ms'] * 1000 / lib['kernels']:.0f}",
        "static_ms": ms(static["step_ms"]), "static_kernels": f"{static['kernels']:,}",
        "static_queued_ms": ms(static["queued_ms"]),
        "static_queued_share": f"{static['queued_ms'] / static['step_ms'] * 100:.0f}",
        "kernels_saved": f"{lib['kernels'] - static['kernels']:,}",
        "kernels_per_layer": f"{(static['kernels']) / 28:.0f}",
        "static_gain": f"{(1 - static['step_ms'] / lib['step_ms']) * 100:.0f}",
        "compiled_ms": ms(comp["default"]["step_ms"]),
        "compiled_x": times(comp["eager_ms"] / comp["default"]["step_ms"]),
        "compiled_kernels": f"{comp['default']['kernels']:,}",
        "compiled_first_s": secs(comp["default"]["first_calls_s"][0]),
        "compiled_same": comp["default"]["same_tokens"],
        "compiled_removed": f"{(1 - comp['default']['kernels'] / comp['eager_kernels']) * 100:.0f}",
        "compiled_min": ms(min(_compiled_times(result, machine))),
        "compiled_max": ms(max(_compiled_times(result, machine))),
        "ro_kernels": f"{comp['reduce-overhead']['kernels']:,}",
        "ro_ms": ms(comp["reduce-overhead"]["step_ms"]),
        "ro_x": times(comp["eager_ms"] / comp["reduce-overhead"]["step_ms"]),
        "ro_first_s": secs(comp["reduce-overhead"]["first_calls_s"][0]),
        "ro_second_s": secs(comp["reduce-overhead"]["first_calls_s"][1]),
        "ro_warm_s": secs(sum(comp["reduce-overhead"]["first_calls_s"])),
        "cached_s": secs(comp["cached_first_call_s"]),
        "compile_tokens": f"{comp['default']['first_calls_s'][0] * 1000 / comp['eager_ms']:,.0f}",
        "graph_eager_ms": ms(graph["eager_ms"]), "capture_ms": ms(graph["capture_ms"]),
        "replay_ms": ms(graph["replay_ms"]), "replay_queued_ms": ms(graph["queued_ms"]),
        "replay_x": times(graph["eager_ms"] / graph["replay_ms"]),
        "replay_vs_lib_x": times(lib["step_ms"] / graph["replay_ms"]),
        "replay_tps": f"{1000 / graph['replay_ms']:.0f}", "lib_tps": f"{1000 / lib['step_ms']:.0f}",
        "saved_ms": ms(graph["eager_ms"] - graph["replay_ms"]),
        "graph_same_scores": graph["same_scores"],
        "graph_moved": f"{shapes['graph_moved']:g}", "graph_off": f"{shapes['graph_off']:.1f}",
        "fusion": {k: {"kernels": fus[k]["kernels"], "us": f"{fus[k]['us']:.0f}",
                       "us_each": f"{fus[k]['us'] / fus[k]['kernels']:.0f}"}
                   for k in ("norm_eager", "norm_compiled", "attention_by_hand", "attention_fused")},
        "batch": {f"b{b}": {"eager": ms(r["eager_ms"]), "compiled": ms(r["compiled_ms"]),
                            "graph": ms(r["graph_ms"]), "both": ms(r["both_ms"]),
                            "x": times(r["eager_ms"] / r["both_ms"]),
                            "saved": ms(r["eager_ms"] - r["both_ms"]),
                            "eager_tps": f"{b / r['eager_ms'] * 1000:,.0f}",
                            "tps": f"{b / r['both_ms'] * 1000:,.0f}"}
                  for b, r in batch.items()},
        "layout": {"batch": lay["batch"], "cache_gb": f"{lay['cache_bytes'] / 1e9:.1f}",
                   "per_eager": ms(lay["per_layer"]["eager_ms"]),
                   "per_compiled": ms(lay["per_layer"]["compiled_ms"]),
                   "stacked_eager": ms(lay["stacked"]["eager_ms"]),
                   "stacked_compiled": ms(lay["stacked"]["compiled_ms"]),
                   "slow_x": times(lay["stacked"]["compiled_ms"] / lay["per_layer"]["compiled_ms"])},
        "shapes": {f"c{i + 1}": {"slots": r["s_max"], "first_s": secs(r["first_s"]),
                                 "ms": ms(r["step_ms"])} for i, r in enumerate(shapes["rows"])},
    }
    return v


def _compiled_times(result, machine: str) -> list[float]:
    """The same compiled step for one sequence, as four different measurements timed it."""
    comp = result(machine, CH, "03_compile")
    return [comp["default"]["step_ms"], comp["reduce-overhead"]["step_ms"],
            result(machine, CH, "05_batch_sweep")["rows"][0]["compiled_ms"],
            result(machine, CH, "06_shape_change")["rows"][0]["step_ms"]]


def _check_prose(result) -> None:
    """Stop the build if a rerun has made a sentence of the chapter false."""
    r = {m: {n: result(m, CH, n) for n in ("01_fusion", "02_static_step", "03_compile",
                                           "04_cuda_graph", "05_batch_sweep", "06_shape_change",
                                           "07_cache_layout")} for m in (MAIN, OTHER)}
    sp, a1 = r[MAIN], r[OTHER]

    def rows(m):
        return {x["batch"]: x for x in m["05_batch_sweep"]["rows"]}

    def saved(m, b):
        return rows(m)[b]["eager_ms"] - rows(m)[b]["both_ms"]

    claims = {
        "the normalisation is eight kernels, and one when compiled":
            all(m["01_fusion"]["norm_eager"]["kernels"] == 8
                and m["01_fusion"]["norm_compiled"]["kernels"] == 1 for m in (sp, a1)),
        "fused attention is several kernels, fewer than by hand":
            all(1 < m["01_fusion"]["attention_fused"]["kernels"]
                < m["01_fusion"]["attention_by_hand"]["kernels"] for m in (sp, a1)),
        "fusion is faster for both pieces on both machines":
            all(m["01_fusion"]["norm_compiled"]["us"] < m["01_fusion"]["norm_eager"]["us"]
                and m["01_fusion"]["attention_fused"]["us"] < m["01_fusion"]["attention_by_hand"]["us"]
                for m in (sp, a1)),
        "a launch costs more on the A100 server":
            a1["01_fusion"]["norm_eager"]["us"] > 1.5 * sp["01_fusion"]["norm_eager"]["us"],
        "our step launches more kernels than the library's, in about the same time":
            all(m["02_static_step"]["static"]["kernels"] > m["02_static_step"]["library"]["kernels"]
                and 0.7 < m["02_static_step"]["static"]["step_ms"]
                / m["02_static_step"]["library"]["step_ms"] < 1.35 for m in (sp, a1)),
        "the two steps agree on every token":
            all(m["02_static_step"]["same_tokens"] == m["02_static_step"]["steps"] for m in (sp, a1)),
        "on the Spark Python is done well before the GPU":
            sp["02_static_step"]["static"]["queued_ms"] < 0.6 * sp["02_static_step"]["static"]["step_ms"],
        "on the A100 server Python and the GPU finish together":
            a1["02_static_step"]["static"]["queued_ms"] > 0.9 * a1["02_static_step"]["static"]["step_ms"],
        "compiling removes most of the launches":
            all(0.15 < m["03_compile"]["default"]["kernels"] / m["03_compile"]["eager_kernels"] < 0.4
                for m in (sp, a1)),
        "compiling is a small gain on the Spark and a large one on the A100 server":
            sp["03_compile"]["eager_ms"] / sp["03_compile"]["default"]["step_ms"] < 1.4
            and a1["03_compile"]["eager_ms"] / a1["03_compile"]["default"]["step_ms"] > 2,
        "the compiler takes longer on the A100 server":
            a1["03_compile"]["default"]["first_calls_s"][0] > sp["03_compile"]["default"]["first_calls_s"][0],
        "reduce-overhead launches the same kernels, and takes the same time on the Spark":
            all(m["03_compile"]["reduce-overhead"]["kernels"] == m["03_compile"]["default"]["kernels"]
                for m in (sp, a1))
            and 0.9 < sp["03_compile"]["reduce-overhead"]["step_ms"]
            / sp["03_compile"]["default"]["step_ms"] < 1.1,
        "the A100 server's second block is faster, and its compiled step varies between scripts":
            a1["03_compile"]["reduce-overhead"]["step_ms"] < a1["03_compile"]["default"]["step_ms"]
            and max(_compiled_times(result, OTHER)) > 1.25 * min(_compiled_times(result, OTHER)),
        "the compiled step agrees with the plain one on every token":
            all(m["03_compile"][mode]["same_tokens"] == m["03_compile"]["steps"]
                for m in (sp, a1) for mode in ("default", "reduce-overhead")),
        "work on disk makes the second compilation several times shorter":
            all(m["03_compile"]["cached_first_call_s"] < 0.3 * m["03_compile"]["default"]["first_calls_s"][0]
                for m in (sp, a1)),
        "a recording gives the same tokens": all(m["04_cuda_graph"]["same_tokens"] for m in (sp, a1)),
        "a recording gives the same scores, bit for bit, on every step":
            all(m["04_cuda_graph"]["same_scores"] == m["04_cuda_graph"]["steps"] for m in (sp, a1)),
        "the first compilation takes seconds in both scripts that time it":
            all(m["06_shape_change"]["rows"][0]["first_s"] > 3
                and m["03_compile"]["default"]["first_calls_s"][0] > 3 for m in (sp, a1)),
        "recording costs about one token":
            all(m["04_cuda_graph"]["capture_ms"] < 2 * m["04_cuda_graph"]["eager_ms"] for m in (sp, a1)),
        "replay is a small gain on the Spark and a large one on the A100 server":
            sp["04_cuda_graph"]["eager_ms"] / sp["04_cuda_graph"]["replay_ms"] < 1.4
            and a1["04_cuda_graph"]["eager_ms"] / a1["04_cuda_graph"]["replay_ms"] > 2,
        "compiled then recorded is the best version for one sequence":
            all(rows(m)[1]["both_ms"] <= min(rows(m)[1][k] for k in ("eager_ms", "compiled_ms", "graph_ms"))
                for m in (sp, a1)),
        "the Spark saves about the same milliseconds at 1 and at 64":
            0.5 < saved(sp, 64) / saved(sp, 1) < 2,
        "the plain line is nearly flat on the A100 server":
            rows(a1)[64]["eager_ms"] < 1.25 * rows(a1)[1]["eager_ms"],
        "the gain at 64 is smaller than at 1 on the A100 server, and still a gain":
            1.2 < rows(a1)[64]["eager_ms"] / rows(a1)[64]["both_ms"]
            < rows(a1)[1]["eager_ms"] / rows(a1)[1]["both_ms"],
        "four sequences are quicker than one on the Spark":
            rows(sp)[4]["eager_ms"] < rows(sp)[1]["eager_ms"],
        "the second shape recompiles and later shapes do not":
            all(m["06_shape_change"]["rows"][1]["first_s"] > 3
                and all(x["first_s"] < 0.5 for x in m["06_shape_change"]["rows"][2:])
                and all(x["same"] for x in m["06_shape_change"]["rows"]) for m in (sp, a1)),
        "the recording does not notice new tensors":
            all(m["06_shape_change"]["graph_moved"] == 0 and m["06_shape_change"]["graph_off"] > 1
                for m in (sp, a1)),
        "the stacked cache makes the compiled step slower than the plain one":
            all(m["07_cache_layout"]["stacked"]["compiled_ms"] > 1.15 * m["07_cache_layout"]["stacked"]["eager_ms"]
                and m["07_cache_layout"]["stacked"]["compiled_ms"]
                > 3 * m["07_cache_layout"]["per_layer"]["compiled_ms"]
                and m["07_cache_layout"]["per_layer"]["compiled_ms"] < m["07_cache_layout"]["per_layer"]["eager_ms"]
                for m in (sp, a1)),
    }
    false = [name for name, holds in claims.items() if not holds]
    if false:
        raise SystemExit(f"chapter 17 says things the results no longer show: {false}")


def variables(result) -> dict:
    _check_prose(result)
    lib = {m: result(m, CH, "02_static_step")["library"] for m in (MAIN, OTHER)}
    ratio = lib[OTHER]["queued_ms"] / lib[MAIN]["queued_ms"]
    return {"c17": {"launch_ratio": times(ratio), MAIN: _machine(result, MAIN),
                    OTHER: _machine(result, OTHER)}}
