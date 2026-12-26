"""Chapter 3, measuring inference: figures, the animation, code panels, outputs and numbers."""

from __future__ import annotations

import math

from bookkit import charts
from bookkit.figures import flow
from bookkit.svg import Fig

CH = "03-measuring-inference"
CODE = f"code/{CH}"
MAIN, OTHER = "spark", "a100"
PRICE = 2.0  # dollars for one GPU hour: a round figure for the cost arithmetic, not a quote


# ---------------------------------------------------------------- small chart helpers


def _legend(f: Fig, items: list[tuple[str, str]], right: float, y: float = 16) -> None:
    """Line-and-name pairs, right-aligned in the top margin, where no data can reach."""
    x = right
    for name, cls in reversed(items):
        w = 6.9 * len(name)
        f.text(x, y, name, "f-tick strong", "end")
        f.o.append(f'<line x1="{x - w - 28:g}" y1="{y - 4:g}" x2="{x - w - 6:g}" y2="{y - 4:g}" '
                   f'class="f-series {cls}"/>')
        x -= w + 46


def _lines(label, xlabels, series, ylabel, xlabel, ymax=None):
    """Like charts.line_chart, with a legend in the margin so close lines stay readable."""
    ymax = ymax or charts.nice_max(max(max(v) for _, v, _ in series))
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
    _legend(f, [(name, cls) for name, _, cls in series], x1)
    return f


def _bars(label, xlabels, values, texts, ylabel, xlabel, ymax=None):
    """Like charts.bar_chart, with the text above each bar given by the caller."""
    ymax = ymax or charts.nice_max(max(values))
    f, (x0, x1, y0, y1) = charts._frame(label, ylabel, xlabel, ymax)
    slot = (x1 - x0) / len(values)
    for i, (lab, v, text) in enumerate(zip(xlabels, values, texts, strict=True)):
        bh = (y0 - y1) * v / ymax
        bx = x0 + i * slot + slot * 0.22
        f.rect(bx, y0 - bh, slot * 0.56, bh, "f-bar")
        f.text(bx + slot * 0.28, y0 - bh - 7, text, "f-tick strong", "middle")
        f.text(bx + slot * 0.28, y0 + 18, lab, "f-tick", "middle")
    return f


def _hbars(label, rows, scale_max, w=700, name_w=250):
    """Horizontal bars on one scale. rows: (name, value, text beside the bar, css class)."""
    bar_h, gap, x0 = 26, 12, name_w + 10
    f = Fig(w, 16 + len(rows) * (bar_h + gap) + 4, label)
    room = w - x0 - 150
    for i, (name, value, text, cls) in enumerate(rows):
        y = 14 + i * (bar_h + gap)
        f.text(name_w, y + 18, name, "f-lbl small", "end")
        f.rect(x0, y, max(1.5, room * value / scale_max), bar_h, cls)
        f.text(x0 + max(1.5, room * value / scale_max) + 10, y + 18, text, "f-tick strong")
    return f


def pct(share: float) -> str:
    """A share as a percentage that never rounds a small number to zero."""
    v = share * 100
    return f"{v:.0f}" if v >= 10 else f"{v:.1f}" if v >= 1 else f"{v:.2f}"


def ms(v: float) -> str:
    return f"{v:.0f}" if v >= 100 else f"{v:.1f}"


def secs(v_ms: float) -> str:
    v = v_ms / 1000
    return f"{v:.0f}" if v >= 10 else f"{v:.1f}" if v >= 1 else f"{v:.2f}"


# ---------------------------------------------------------------- diagrams


def anatomy() -> Fig:
    """One request on a time axis, with the span each metric measures."""
    f = Fig(720, 226, "The times of one request and the names they are given")
    x0, y, h = 30, 84, 40
    wait, prefill, step, n = 150, 90, 44, 9
    f.rect(x0, y, wait, h, "f-box soft")
    f.text(x0 + wait / 2, y + 25, "waiting in line", "f-lbl small", "middle")
    f.rect(x0 + wait, y, prefill, h, "f-bar ink")
    f.text(x0 + wait + prefill / 2, y + 25, "prefill", "f-lbl small inv", "middle")
    d0 = x0 + wait + prefill
    for i in range(n):
        f.rect(d0 + i * step, y, step, h, "f-bar")
    end = d0 + n * step

    def span(xa, xb, yy, text, above=True):
        f.line(xa, yy, xb, yy, "f-axis")
        for x in (xa, xb):
            f.line(x, yy - 5, x, yy + 5, "f-axis")
        f.text((xa + xb) / 2, yy - 10 if above else yy + 20, text, "f-lbl small", "middle")

    span(x0, d0, 62, "time to first token (TTFT)")
    span(d0 + 4 * step, d0 + 5 * step, 62, "time per output token (TPOT)")
    span(x0, end, 172, "end-to-end latency", above=False)
    for x, text, anchor in ((x0, "the request arrives", "start"), (d0, "first token", "middle"),
                            (end, "last token", "end")):
        f.line(x, y + h, x, y + h + 8, "f-axis")
        f.text(x, y + h + 24, text, "f-tick", anchor)
    f.text(d0 + n * step / 2 - 6, y + h + 24, "decode: one token per step", "f-tick", "middle")
    f.text(x0, 218, "tokens per second = tokens written / time taken, for one request "
           "or for the whole server", "f-lbl small mute")
    return f


def roofline_fig(m: dict) -> Fig:
    """The measured roofline: achieved arithmetic rate against operations per byte."""
    rows, bw, comp = m["rows"], m["bandwidth_bytes_per_s"], m["compute_flops_per_s"]
    f = Fig(660, 380, "Achieved operations per second against operations per byte moved")
    x0, x1, y0, y1 = 86, 630, 318, 40
    lo_x, hi_x = math.log2(rows[0]["intensity"]) - 0.5, math.log2(rows[-1]["intensity"]) + 0.5
    lo_y = math.floor(math.log10(min(r["flops_per_s"] for r in rows) / 1e12))
    hi_y = math.ceil(math.log10(comp / 1e12) + 0.05)

    def px(v):
        return x0 + (x1 - x0) * (math.log2(v) - lo_x) / (hi_x - lo_x)

    def py(flops):
        return y0 - (y0 - y1) * (math.log10(flops / 1e12) - lo_y) / (hi_y - lo_y)

    for e in range(lo_y, hi_y + 1):
        f.line(x0, py(10**e * 1e12), x1, py(10**e * 1e12), "f-rule")
        f.text(x0 - 8, py(10**e * 1e12) + 4, f"{10.0**e:g}", "f-tick", "end")
    f.line(x0, y0, x1, y0, "f-axis")
    for r in rows:
        f.text(px(r["intensity"]), y0 + 18, f"{r['intensity']:.0f}", "f-tick", "middle")
    f.text(x0 - 62, 20, "TFLOP/s achieved (each line is ten times the one below)", "f-tick")
    f.text((x0 + x1) / 2, y0 + 44, "operations per byte of weights read  (= rows B in the pass)",
           "f-tick", "middle")

    ridge = comp / bw
    left, right = 2**lo_x, 2**hi_x
    roof = [(left, left * bw), (ridge, comp), (right, comp)]
    f.o.append('<polyline points="' + " ".join(f"{px(a):.1f},{py(b):.1f}" for a, b in roof)
               + '" class="f-series a"/>')
    f.o.append(f'<line x1="{px(ridge):.1f}" y1="{py(comp):.1f}" x2="{px(ridge):.1f}" y2="{y0}" '
               'class="f-rule"/>')
    for r in rows:
        f.o.append(f'<circle cx="{px(r["intensity"]):.1f}" cy="{py(r["flops_per_s"]):.1f}" r="5" '
                   'class="f-dot b"/>')
    # Between the two lowest grid lines and left of the ridge, where nothing else is drawn.
    ly = (py(10.0**lo_y * 1e12) + py(10.0 ** (lo_y + 1) * 1e12)) / 2
    lx = min(px(rows[2]["intensity"]) + 14, px(ridge) - 216)
    f.text(lx, ly - 4, "memory-bound:", "f-lbl small")
    f.text(lx, ly + 14, "limit = bandwidth * intensity", "f-lbl small mute")
    f.text(x1 - 4, py(comp) - 12, f"compute-bound: {comp / 1e12:.0f} TFLOP/s", "f-lbl small", "end")
    f.text(px(ridge) + 6, y0 - 8, f"the limits meet at {ridge:.0f}", "f-tick")
    f.swatch(x0 + 14, y1 + 22, "f-cell hot", "measured")
    f.o.append(f'<line x1="{x0 + 14}" y1="{y1 + 40}" x2="{x0 + 28}" y2="{y1 + 40}" class="f-series a"/>')
    f.text(x0 + 36, y1 + 44, "the roofline: the lower of the two limits", "f-lbl small")
    return f


def curve(batch: dict) -> Fig:
    """Latency against throughput: one point per batch size."""
    rows = batch["rows"]
    f = Fig(660, 350, "Time per token against tokens per second as the batch grows")
    x0, x1, y0, y1 = 70, 630, 286, 50
    lo = math.log2(rows[0]["tokens_per_s"]) - 0.5
    hi = math.log2(rows[-1]["tokens_per_s"]) + 0.5
    ymax = charts.nice_max(max(r["step_ms"] for r in rows) * 1.25)

    def px(v):
        return x0 + (x1 - x0) * (math.log2(v) - lo) / (hi - lo)

    def py(v):
        return y0 - (y0 - y1) * v / ymax

    for i in range(5):
        v = ymax * i / 4
        f.line(x0, py(v), x1, py(v), "f-rule")
        f.text(x0 - 8, py(v) + 4, f"{v:g}", "f-tick", "end")
    f.line(x0, y0, x1, y0, "f-axis")
    f.text(x0 - 50, 20, "ms between tokens, for each user", "f-tick")
    f.text((x0 + x1) / 2, y0 + 46, "tokens per second from the whole GPU "
           "(equal distances multiply it by the same factor)", "f-tick", "middle")
    pts = [(px(r["tokens_per_s"]), py(r["step_ms"])) for r in rows]
    f.o.append('<polyline points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
               + '" class="f-series a"/>')
    drawn = []  # x of the tick labels already placed, so that crowded ones are skipped
    order = [len(rows) - 1] + list(range(len(rows) - 1))
    for i in order:
        x = pts[i][0]
        if all(abs(x - other) >= 40 for other in drawn):
            f.text(x, y0 + 18, f"{rows[i]['tokens_per_s']:.0f}", "f-tick", "middle")
            drawn.append(x)
    for i, ((x, y), r) in enumerate(zip(pts, rows, strict=True)):
        f.o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" class="f-dot b"/>')
        nx, ny = pts[i + 1] if i < len(rows) - 1 else pts[i]
        steep = abs(ny - y) > 0.8 * abs(nx - x)  # the line leaves steeply upward from here
        if steep and i < len(rows) - 1:  # the line leaves upward: label below and beside
            f.text(x + 10, y + 13, f"B={r['batch']}", "f-tick strong")
        else:
            f.text(x, y - 14, f"B={r['batch']}", "f-tick strong", "middle")
    return f


def limits_map() -> Fig:
    """Each limit on the left, the family of techniques that addresses it on the right."""
    rows = [
        ("The fixed cost of a step", "Python and thousands of kernel launches",
         "Do more with each launch", "batching, compiled graphs, a serving engine"),
        ("Reading the weights", "memory bandwidth, paid on every step",
         "Move fewer bytes for each token", "quantised weights, smaller models, batching"),
        ("The arithmetic", "long prompts and large batches",
         "Do less work, or add hardware", "reused prefixes, faster kernels, more GPUs"),
        ("Memory for the caches", "one KV cache for every conversation",
         "Store less, and pack it well", "paged allocation, a compressed cache"),
        ("Waiting in line", "the tail of the latency",
         "Decide who runs, and when", "continuous batching, admission limits, replicas"),
    ]
    lw, rw, h, gap, x0 = 310, 360, 58, 14, 12
    f = Fig(x0 * 2 + lw + 54 + rw, 46 + len(rows) * (h + gap), "From each limit to what addresses it")
    f.tag(x0, 6, "what limits the system")
    f.tag(x0 + lw + 54, 6, "what addresses it")
    for i, (a, a_sub, b, b_sub) in enumerate(rows):
        y = 38 + i * (h + gap)
        f.box(x0, y, lw, h, a, a_sub, "f-box soft", big=True)
        f.wire([(x0 + lw, y + h / 2), (x0 + lw + 53, y + h / 2)])
        f.box(x0 + lw + 54, y, rw, h, b, b_sub, big=True)
    return f


# ---------------------------------------------------------------- the animation


def batch_frame(rows: list[dict], i: int, weights_gb: float, compute: float,
                flops_token: float) -> Fig:
    """One decode step at batch size rows[i]: what goes in, and what it costs."""
    r = rows[i]
    B = r["batch"]
    f = Fig(720, 300, f"A decode step carrying {B} sequences")
    side = max(8, math.isqrt(rows[-1]["batch"] - 1) + 1)
    cell = 144 / side
    gx, gy = 24, 66
    f.tag(gx, 30, "new tokens in this pass")
    for k in range(side * side):
        cx, cy = gx + (k % side) * cell, gy + (k // side) * cell
        f.rect(cx, cy, cell - 2, cell - 2, "f-cell hot" if k < B else "f-cell")
    f.text(gx + 72, gy + 144 + 26, f"B = {B}", "f-lbl head", "middle")
    f.text(gx + 72, gy + 144 + 46, "one token for each sequence", "f-lbl small mute", "middle")

    f.wire([(gx + 150, 138), (204, 138)])
    f.rect(206, 84, 150, 108, "f-box dark")
    f.text(281, 128, "one pass", "f-lbl head inv", "middle")
    f.text(281, 152, f"{weights_gb:.1f} GB of weights", "f-lbl small inv", "middle")
    f.text(281, 170, "read once", "f-lbl small inv", "middle")
    f.wire([(356, 138), (385, 138)])
    f.rect(386, 22, 326, 256, "f-panel")

    bx, room = 404, 196
    t_max = max(x["step_ms"] for x in rows)
    tps_max = max(x["tokens_per_s"] for x in rows)
    used = B * flops_token / (r["step_ms"] / 1000) / compute
    bars = [("time of the step", r["step_ms"] / t_max, f"{ms(r['step_ms'])} ms", "f-bar ink"),
            ("tokens per second, all sequences", r["tokens_per_s"] / tps_max,
             f"{r['tokens_per_s']:,.0f}", "f-bar"),
            ("share of the arithmetic limit in use", min(1.0, used), f"{pct(used)}%", "f-bar ink")]
    for k, (name, frac, text, cls) in enumerate(bars):
        y = 60 + k * 76
        f.text(bx, y, name, "f-lbl small")
        f.rect(bx, y + 10, room, 24, "f-cell")
        f.rect(bx, y + 10, max(1.5, room * frac), 24, cls)
        f.text(bx + room + 10, y + 27, text, "f-tick strong")
    return f


# ---------------------------------------------------------------- what the build collects


def figures(result) -> dict:
    q = result(MAIN, CH, "01_request_metrics")
    m = result(MAIN, CH, "02_machine_limits")
    reg = result(MAIN, CH, "03_two_regimes")
    prof = result(MAIN, CH, "04_decode_overhead")
    part = result(MAIN, CH, "05_decode_parts")
    batch = result(MAIN, CH, "06_batch_decode")
    pred = result(MAIN, CH, "07_back_of_envelope")
    loads = [f"{r['load']:.0%}" for r in q["rows"]]
    parts = sorted(part["parts_ms"].items(), key=lambda kv: -kv[1])
    total = part["hooked_step_ms"]
    top = max(prof["step_ms"], prof["twin_step_ms"])
    return {
        "c03_anatomy": anatomy(),
        "c03_tail": _lines(
            "Median and 99th percentile of the time to first token as the server gets busier",
            loads, [("99th percentile", [r["ttft_p99_ms"] / 1000 for r in q["rows"]], "a"),
                    ("median", [r["ttft_p50_ms"] / 1000 for r in q["rows"]], "b")],
            "seconds until the first token", "share of the time the server is busy"),
        "c03_goodput": _lines(
            "Requests arriving and requests answered on time as the server gets busier",
            loads, [("requests arriving", [r["arrivals_per_s"] for r in q["rows"]], "a"),
                    ("first token on time", [r["goodput_per_s"] for r in q["rows"]], "b")],
            "requests per second", "share of the time the server is busy"),
        "c03_roofline": roofline_fig(m),
        "c03_regimes": _bars(
            "Share of the machine's compute rate that each pass of the model achieves",
            [("decode: 1" if r["kind"] == "decode" else f"{r['tokens']:,}") for r in reg["rows"]],
            [r["compute_share"] * 100 for r in reg["rows"]],
            [pct(r["compute_share"]) + "%" for r in reg["rows"]],
            "% of the compute rate in use", "tokens carried by one pass (the rest are prefill)",
            ymax=100),
        "c03_floor": _hbars("The whole decode step, the moment it was queued, and the tiny twin", [
            ("the whole decode step", prof["step_ms"], f"{ms(prof['step_ms'])} ms", "f-bar ink"),
            ("Python had queued it after", prof["queued_ms"], f"{ms(prof['queued_ms'])} ms",
             "f-bar ink"),
            ("the same step in the tiny twin", prof["twin_step_ms"],
             f"{ms(prof['twin_step_ms'])} ms", "f-bar")], top),
        "c03_parts": _hbars("One decode step, part by part", [
            (name, v, f"{v:.1f} ms, {v / total:.0%}", "f-bar ink") for name, v in parts],
            parts[0][1]),
        "c03_batch_time": _lines(
            "Measured and predicted time of one decode step as the batch grows",
            [str(r["batch"]) for r in pred["rows"]],
            [("measured", [r["measured_ms"] for r in pred["rows"]], "a"),
             ("predicted", [r["ms"] for r in pred["rows"]], "b")],
            "ms for one decode step", "sequences decoded together (B)",
            ymax=charts.nice_max(max(max(r["measured_ms"], r["ms"]) for r in pred["rows"]) * 1.2)),
        "c03_batch_tps": charts.bar_chart(
            "Tokens per second from one GPU as the batch grows",
            [str(r["batch"]) for r in batch["rows"]], [r["tokens_per_s"] for r in batch["rows"]],
            "tokens per second, all sequences together", "sequences decoded together (B)"),
        "c03_curve": curve(batch),
        "c03_map": limits_map(),
        "c03_flow": flow("Timing one decode step at batch size B", [
            ("B sequences", "each with its context"),
            ("Prefill", "one pass fills B caches"),
            ("Warm up", "a few steps at this shape"),
            ("Time the step", "B new tokens in one pass"),
            ("Tokens per second", "B tokens every step")]),
    }


def animations(result) -> dict:
    batch = result(MAIN, CH, "06_batch_decode")["rows"]
    m = result(MAIN, CH, "02_machine_limits")
    reg = result(MAIN, CH, "03_two_regimes")
    frames = []
    for i, r in enumerate(batch):
        if r["batch"] > 64:
            continue
        slower = r["step_ms"] / batch[0]["step_ms"]
        caption = ("One sequence: the step is paid for by a single token." if i == 0 else
                   f"{r['batch']} sequences share the pass: {r['batch']} times the tokens, "
                   f"and the step takes {slower:.2f} times as long.")
        frames.append((batch_frame([b for b in batch if b["batch"] <= 64], i,
                                   reg["weights_bytes"] / 1e9, m["compute_flops_per_s"],
                                   reg["flops_per_token"]), caption))
    return {"c03_batch": frames}


PANELS = {
    "c03_time_decode": ("c03_flow", f"{CODE}/06_batch_decode.py", "time_decode",
                        {1: ["ids = prompt.repeat", "# B sequences", "# here, which"],
                         2: ["# prefill fills", "# (B, 1)"],
                         4: ["times = []", "for _ in range(STEPS)", "torch.cuda.synchronize()",
                             "start = time.perf_counter()", "# B tokens in", "times.append"],
                         3: ["# warm up", "out = model(nxt, cache=out.cache, use_cache=True)"],
                         5: ["step_ms", "cache_bytes", "for layer in out.cache", "tokens_per_s",
                             "return {"]}, "code-wide"),
}

LISTINGS = {
    "c03_percentile": (f"{CODE}/metrics.py", "percentile"),
    "c03_replay": (f"{CODE}/metrics.py", "replay_queue"),
    "c03_decode_step": (f"{CODE}/04_decode_overhead.py", "decode_step"),
    "c03_one_pass": (f"{CODE}/02_machine_limits.py", ("def one_pass", "achieved = flops")),
    "c03_watch": (f"{CODE}/05_decode_parts.py", "watch"),
    "c03_predict": (f"{CODE}/roofline.py", "predict_step_ms"),
}

OUTPUTS = {
    "c03_metrics": (MAIN, CH, "01_request_metrics"),
    "c03_limits": (MAIN, CH, "02_machine_limits"),
    "c03_regimes": (MAIN, CH, "03_two_regimes"),
    "c03_overhead": (MAIN, CH, "04_decode_overhead"),
    "c03_overhead_a100": (OTHER, CH, "04_decode_overhead"),
    "c03_parts": (MAIN, CH, "05_decode_parts"),
    "c03_batch": (MAIN, CH, "06_batch_decode"),
    "c03_envelope": (MAIN, CH, "07_back_of_envelope"),
}


def _machine(result, machine: str) -> dict:
    q = result(machine, CH, "01_request_metrics")
    m = result(machine, CH, "02_machine_limits")
    reg = result(machine, CH, "03_two_regimes")
    prof = result(machine, CH, "04_decode_overhead")
    part = result(machine, CH, "05_decode_parts")
    batch = result(machine, CH, "06_batch_decode")["rows"]
    pred = result(machine, CH, "07_back_of_envelope")["rows"]
    bw, comp = m["bandwidth_bytes_per_s"], m["compute_flops_per_s"]
    decode = reg["rows"][0]
    longest = reg["rows"][-1]
    parts, total = part["parts_ms"], part["hooked_step_ms"]
    b1 = batch[0]
    b64 = next(r for r in batch if r["batch"] == 64)
    last = batch[-1]
    p1 = pred[0]
    p64 = next(r for r in pred if r["batch"] == 64)
    first = q["requests"][0]
    return {
        "bandwidth": f"{bw / 1e9:,.0f}", "compute": f"{comp / 1e12:.0f}",
        "ridge": f"{comp / bw:.0f}",
        "roof_b1_ms": ms(m["rows"][0]["ms"]), "roof_b64_ms": ms(m["rows"][3]["ms"]),
        "roof_last_ms": ms(m["rows"][-1]["ms"]),
        "roof_last_share": pct(m["rows"][-1]["flops_per_s"] / comp),
        "roof_b1_gbs": f"{m['rows'][0]['bytes_per_s'] / 1e9:,.0f}",
        "roof_gb": f"{m['weights_bytes'] / 1e9:.1f}",
        "weights_gb": f"{reg['weights_bytes'] / 1e9:.2f}",
        "gflop_token": f"{reg['flops_per_token'] / 1e9:.2f}",
        "decode_ms": ms(decode["ms"]), "decode_compute": pct(decode["compute_share"]),
        "decode_memory": pct(decode["memory_share"]),
        "decode_gbs": f"{decode['bytes_per_s'] / 1e9:.0f}",
        "prefill_tokens": f"{longest['tokens']:,}", "prefill_ms": ms(longest["ms"]),
        "prefill_compute": pct(longest["compute_share"]),
        "prefill_tflops": f"{longest['flops_per_s'] / 1e12:.0f}",
        "prefill_intensity": f"{longest['intensity']:,.0f}",
        "step_ms": ms(prof["step_ms"]), "queued_ms": ms(prof["queued_ms"]),
        "queued_share": pct(prof["queued_ms"] / prof["step_ms"]),
        "twin_ms": ms(prof["twin_step_ms"]),
        "twin_share": pct(prof["twin_step_ms"] / prof["step_ms"]),
        "twin_factor": f"{prof['parameters'] / prof['twin_parameters']:,.0f}",
        "kernels": f"{prof['kernels']:,}",
        "us_per_kernel": f"{prof['twin_step_ms'] * 1000 / max(1, prof['kernels']):.0f}",
        "attention_share": pct(parts["attention"] / total),
        "ff_share": pct(parts["feed-forward"] / total),
        "norm_share": pct(parts["norms"] / total),
        "head_share": pct(parts["output layer"] / total), "vocab": f"{reg['vocab']:,}", "layers": reg["layers"],
        "attention_ms": ms(parts["attention"]), "ff_ms": ms(parts["feed-forward"]),
        "b1_ms": ms(b1["step_ms"]), "b1_tps": f"{b1['tokens_per_s']:.0f}",
        "b64_ms": ms(b64["step_ms"]), "b64_tps": f"{b64['tokens_per_s']:,.0f}",
        "b64_gain": f"{b64['tokens_per_s'] / b1['tokens_per_s']:.0f}",
        "b64_slower": f"{b64['step_ms'] / b1['step_ms']:.2f}",
        "b64_each": f"{1000 / b64['step_ms']:.0f}",
        "last_batch": last["batch"], "last_ms": ms(last["step_ms"]),
        "last_tps": f"{last['tokens_per_s']:,.0f}",
        "last_slower": f"{last['step_ms'] / b1['step_ms']:.2f}",
        "last_each": f"{1000 / last['step_ms']:.0f}",
        "pred_b1_ms": ms(p1["ms"]), "pred_b1_overhead": ms(p1["overhead_ms"]),
        "pred_b1_memory": ms(p1["memory_ms"]), "pred_b1_compute": f"{p1['compute_ms']:.2f}",
        "pred_b1_ratio": f"{p1['ratio']:.2f}",
        "pred_min_ratio": f"{min(r['ratio'] for r in pred):.2f}",
        "pred_max_ratio": f"{max(r['ratio'] for r in pred):.2f}",
        "pred_b64_ms": ms(p64["ms"]), "pred_b64_memory": ms(p64["memory_ms"]),
        "pred_b64_compute": ms(p64["compute_ms"]),
        "capacity": f"{q['capacity_per_s']:.2f}", "service_s": secs(q["mean_service_ms"]),
        "last_gain": f"{last['tokens_per_s'] / b1['tokens_per_s']:.0f}",
        "b2_ms": ms(batch[1]["step_ms"]),
        "pred_last_ms": ms(pred[-1]["ms"]), "pred_last_measured": ms(pred[-1]["measured_ms"]),
        "pred_last_compute": ms(pred[-1]["compute_ms"]),
        "pred_last_memory": ms(pred[-1]["memory_ms"]),
        "pred_b1_measured": ms(p1["measured_ms"]),
        "cost_b1": f"{PRICE / (b1['tokens_per_s'] * 3600) * 1e6:.2f}",
        "cost_b64": f"{PRICE / (b64['tokens_per_s'] * 3600) * 1e6:.2f}",
        "cost_last": f"{PRICE / (last['tokens_per_s'] * 3600) * 1e6:.2f}",
        "first_prompt": f"{first['prompt_tokens']:,}", "first_answer": first["output_tokens"],
        "first_ttft": ms(first["prefill_ms"]), "first_tpot": ms(first["tpot_ms"]),
        "first_e2e": secs(first["prefill_ms"] + first["decode_ms"]),
        "target_s": f"{q['ttft_target_ms'] / 1000:.0f}",
        "arrivals": f"{q['arrivals']:,}", "requests": len(q["requests"]),
        "load": {f"l{round(r['load'] * 100)}": {
            "mean": secs(r["ttft_mean_ms"]), "p50": secs(r["ttft_p50_ms"]),
            "p90": secs(r["ttft_p90_ms"]), "p99": secs(r["ttft_p99_ms"]),
            "on_time": f"{r['on_time']:.0%}", "goodput": f"{r['goodput_per_s']:.2f}",
            "rate": f"{r['arrivals_per_s']:.2f}", "tokens": f"{r['tokens_per_s']:.0f}",
            "tail_ratio": f"{r['ttft_p99_ms'] / max(r['ttft_p50_ms'], 1e-9):.0f}"}
            for r in q["rows"]},
        "best_goodput_load": f"{max(q['rows'], key=lambda r: r['goodput_per_s'])['load']:.0%}",
        "best_goodput": f"{max(r['goodput_per_s'] for r in q['rows']):.2f}",
    }


def _check_prose(result) -> None:
    """Stop the build if a rerun has made a sentence of the chapter false."""
    main = {n: result(MAIN, CH, n) for n in ("01_request_metrics", "04_decode_overhead",
                                              "05_decode_parts", "06_batch_decode",
                                              "07_back_of_envelope", "03_two_regimes")}
    other = {n: result(OTHER, CH, n) for n in ("04_decode_overhead", "05_decode_parts",
                                                "02_machine_limits")}
    limits = result(MAIN, CH, "02_machine_limits")
    q, batch = main["01_request_metrics"]["rows"], main["06_batch_decode"]["rows"]
    goodput = [r["goodput_per_s"] for r in q]
    b = {r["batch"]: r for r in batch}
    claims = {
        "goodput peaks inside the range of loads": 0 < goodput.index(max(goodput)) < len(q) - 1,
        "the p99 is several times the median at every load":
            all(r["ttft_p99_ms"] > 3 * r["ttft_p50_ms"] for r in q),
        "the Spark queues a step well before the GPU finishes it":
            main["04_decode_overhead"]["queued_ms"] < 0.6 * main["04_decode_overhead"]["step_ms"],
        "on the A100 server Python returns as the GPU finishes":
            other["04_decode_overhead"]["queued_ms"] > 0.9 * other["04_decode_overhead"]["step_ms"],
        "the A100 server's decode step is no faster than the Spark's":
            other["04_decode_overhead"]["step_ms"] > 0.97 * main["04_decode_overhead"]["step_ms"],
        "the A100 server has the higher limits":
            other["02_machine_limits"]["bandwidth_bytes_per_s"] > limits["bandwidth_bytes_per_s"]
            and other["02_machine_limits"]["compute_flops_per_s"] > limits["compute_flops_per_s"],
        "feed-forward is the largest part on the Spark":
            max(main["05_decode_parts"]["parts_ms"], key=main["05_decode_parts"]["parts_ms"].get)
            == "feed-forward",
        "attention is the largest part on the A100 server":
            max(other["05_decode_parts"]["parts_ms"], key=other["05_decode_parts"]["parts_ms"].get)
            == "attention",
        "two sequences are no slower than one on the Spark":
            b[2]["step_ms"] <= 1.02 * b[1]["step_ms"],
        "64 sequences cost under half as much again as one": b[64]["step_ms"] < 1.5 * b[1]["step_ms"],
        "the step climbs beyond 64": batch[-1]["step_ms"] > 1.5 * b[64]["step_ms"],
        "the envelope is within a quarter of the measurement":
            all(0.75 < r["ratio"] < 1.25 for r in main["07_back_of_envelope"]["rows"]),
        "memory, not compute, is the larger data term at every batch":
            all(r["memory_ms"] > r["compute_ms"] for r in main["07_back_of_envelope"]["rows"]),
        "a decode step uses under 1% of the compute rate":
            main["03_two_regimes"]["rows"][0]["compute_share"] < 0.01,
        "the longest prefill uses over a third of the compute rate":
            main["03_two_regimes"]["rows"][-1]["compute_share"] > 1 / 3,
    }
    false = [name for name, holds in claims.items() if not holds]
    if false:
        raise SystemExit(f"chapter 3 says things the results no longer show: {false}")


def variables(result) -> dict:
    _check_prose(result)
    return {"c03": {"price": f"{PRICE:.0f}", MAIN: _machine(result, MAIN),
                    OTHER: _machine(result, OTHER)}}
