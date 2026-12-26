"""Chapter 14, smaller weights: figures, the animation, panels and numbers."""

from __future__ import annotations

from bookkit import charts
from bookkit.figures import flow
from bookkit.svg import Fig

CH = "14-smaller-weights"
CLIPS = [1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3]

# Short names for the bars of a chart, and keys for the numbers quoted in the text.
WAYS = {
    "8-bit, one step per matrix": ("8 mat", "b8_matrix"),
    "8-bit, a step per row": ("8 row", "b8_row"),
    "8-bit float, scaled per row": ("8 float", "fp8"),
    "4-bit, one step per matrix": ("4 mat", "b4_matrix"),
    "4-bit, a step per row": ("4 row", "b4_row"),
    "4-bit, a step per row, asymmetric": ("4 row a", "b4_row_asym"),
    "4-bit, a step per 128 weights": ("4 g", "b4_group"),
    "4-bit, a step per 128, asymmetric": ("4 g a", "b4_group_asym"),
    "3-bit, a step per 128, asymmetric": ("3 g a", "b3_group_asym"),
}
FORMATS = {"32-bit float": "f32", "16-bit float": "f16", "8-bit integer": "i8",
           "4-bit integer": "i4"}


# ------------------------------------------------------------------ small sums on one row

def snap(row: list[float], step: float, top: int = 7) -> list[float]:
    """A row on a symmetric grid of 2 * top + 1 levels, `step` apart."""
    return [max(-top, min(top, round(v / step))) * step for v in row]


def rel_error(a: list[float], b: list[float]) -> float:
    return (sum((x - y) ** 2 for x, y in zip(a, b, strict=True))
            / sum(y * y for y in b)) ** 0.5


def best_clip(row: list[float]) -> float:
    peak = max(abs(v) for v in row)
    return min(CLIPS, key=lambda c: rel_error(snap(row, peak * c / 7), row))


# ------------------------------------------------------------------ drawings

def snap_frame(r: dict, stage: int) -> Fig:
    """One real row of weights as a histogram, with a 4-bit grid laid over it three ways."""
    row = r["row"]
    peak = max(abs(v) for v in row)
    clip = best_clip(row)
    steps = {"matrix": r["matrix_peak"] / 7, "row": peak / 7, "clip": peak * clip / 7}
    kind = [None, "matrix", "matrix", "row", "row", "clip", "clip"][stage]
    snapped = stage in (2, 4, 6)
    W, x0, x1, base, top = 720, 30, 690, 268, 64
    lim = peak * 1.08
    f = Fig(W, 318, "A row of weights and the levels of a 4-bit grid")

    def x(v):
        return (x0 + x1) / 2 + (x1 - x0) / 2 * v / lim

    f.rect(x0, top - 8, x1 - x0, base - top + 8, "f-box soft")
    bins = 81
    counts = [0] * bins
    for v in row:
        counts[min(bins - 1, int((v + lim) / (2 * lim) * bins))] += 1
    bw = (x1 - x0) / bins
    for i, c in enumerate(counts):
        if c:
            h = (base - top) * c / max(counts)
            f.rect(x0 + i * bw + 0.8, base - h, bw - 1.6, h, "f-cell waste" if snapped else "f-tag")
    if kind:
        step = steps[kind]
        levels = [k * step for k in range(-7, 8) if abs(k * step) <= lim]
        stored = snap(row, step)
        for lv in levels:
            f.line(x(lv), top - 8, x(lv), base, "f-axis" if not snapped else "f-rule")
        if snapped:
            share = {lv: sum(1 for s in stored if abs(s - lv) < step / 4) / len(row) for lv in levels}
            for lv, s in share.items():
                h = (base - top) * s / max(share.values())
                f.rect(x(lv) - 5, base - h, 10, max(h, 0.8), "f-cell hot")
                f.rect(x(lv) - 5, base - h, 10, max(h, 0.8), "f-chip ghost")
    f.line(x0, base, x1, base, "f-axis")
    for v in (-peak, 0, peak):
        f.line(x(v), base, x(v), base + 5, "f-axis")
        f.text(x(v), base + 20, f"{v:.2f}" if v else "0", "f-tick", "middle")
    f.text((x0 + x1) / 2, 310, f"value of a weight (the {len(row):,} weights of one row)", "f-tick",
           "middle")
    title = ["one row, as trained", "levels: one step for the matrix", "stored: one step for the matrix",
             "levels: a step for this row", "stored: a step for this row",
             f"levels: covering {clip:g} of the row's range",
             f"stored: covering {clip:g} of the row's range"][stage]
    f.tag(x0, 12, title)
    if kind:
        stored = snap(row, steps[kind])
        note = (f"error {100 * rel_error(stored, row):.0f}% of the row" if snapped
                else f"levels {steps[kind]:.3f} apart")
        f.text(x1, 26, note, "f-lbl small", "end")
    return f


def snap_captions(r: dict) -> list[str]:
    row = r["row"]
    peak = max(abs(v) for v in row)
    clip = best_clip(row)
    m = snap(row, r["matrix_peak"] / 7)
    inside = sum(1 for k in range(-7, 8) if abs(k * r["matrix_peak"] / 7) <= peak)
    zeros = 100 * sum(1 for v in m if v == 0) / len(row)
    beyond = sum(1 for v in row if abs(v) > peak * clip)
    return [
        f"One row of a real matrix: {len(row):,} weights, most of them close to zero.",
        f"One step for the whole matrix. Its 15 levels must reach {r['matrix_peak']:.2f}, "
        f"so only {inside} of them fall inside this row.",
        f"Every weight snaps to its nearest level: {zeros:.0f}% of the row is stored as zero.",
        f"A step for this row alone. The 15 levels now reach only {peak:.2f}, the row's own largest entry.",
        "Snap again. The row keeps its shape: the marigold bars follow the grey ones.",
        f"Cover {clip:g} of the range. The levels move closer together where the weights are.",
        f"The {beyond} weights beyond the outer levels are pulled in to them, and the error falls again.",
    ]


def ladders(r: dict) -> Fig:
    """The levels of three formats between zero and the largest value, drawn to scale."""
    int8, fp8 = r["levels"]["int8"], r["levels"]["fp8"]
    int4 = [k / 7 for k in range(8)]
    f = Fig(720, 372, "Levels of a 4-bit integer, an 8-bit integer and an 8-bit float")
    x0, x1 = 30, 690

    zx = x0 + (x1 - x0) / 16  # the right edge of the part that is enlarged below

    def lane(y, levels, label, lo, hi):
        f.line(x0, y, x1, y, "f-rule")
        inside = [v for v in levels if lo <= v <= hi]
        for v in inside:
            px = x0 + (x1 - x0) * (v - lo) / (hi - lo)
            f.line(px, y - 9, px, y + 9, "f-axis")
        f.text(zx + 10, y - 15, label, "f-lbl small")
        f.text(x1, y - 15, f"{len(inside)} level{'s' if len(inside) > 1 else ''} here",
               "f-lbl small mute", "end")

    f.tag(x0, 4, "from zero (left) to the largest value (right)")
    lane(64, int4, "4-bit integer", 0, 1)
    lane(110, int8, "8-bit integer", 0, 1)
    lane(156, fp8, "8-bit float", 0, 1)
    # The first sixteenth of the line, enlarged, where most weights are.
    f.rect(x0 - 3, 50, zx - x0 + 6, 120, "f-chip ghost")
    f.wire([(x0 - 3, 170), (x0 - 3, 222)], arrow=False)
    f.wire([(zx + 3, 170), (x1, 222)], arrow=False)
    f.tag(x0 + 24, 200, "the first sixteenth, enlarged")  # below the slanting line
    lane(262, int4, "4-bit integer", 0, 1 / 16)
    lane(308, int8, "8-bit integer", 0, 1 / 16)
    lane(354, fp8, "8-bit float", 0, 1 / 16)
    return f


def one_sided(r: dict) -> Fig:
    """Fifteen symmetric levels and sixteen asymmetric ones over values that sit on one side."""
    lo, hi = r["gate_range"]
    used = {(t["bits"], t["symmetric"]): t["levels_used"] for t in r["one_sided"]}
    f = Fig(720, 232, "Symmetric and asymmetric levels over one-sided values")
    x0, x1 = 40, 680
    lim = max(abs(lo), abs(hi))

    def x(v):
        return (x0 + x1) / 2 + (x1 - x0) / 2 * v / lim

    for y, label, levels, n in (
            (76, "symmetric: the same reach on both sides of zero",
             [k * lim / 7 for k in range(-7, 8)], used[(4, True)]),
            (166, "asymmetric: from the smallest value to the largest",
             [lo + k * (hi - lo) / 15 for k in range(16)], used[(4, False)])):
        f.rect(x(lo), y - 7, x(hi) - x(lo), 14, "f-cell hot")
        f.line(x0, y, x1, y, "f-rule")
        for lv in levels:
            f.line(x(lv), y - 13, x(lv), y + 13, "f-axis")
        f.text(x0, y - 24, label, "f-lbl small")
        f.text(x1, y - 24, f"{n} of {len(levels)} levels used", "f-lbl small", "end")
    for v in (-lim, 0, lim):
        f.text(x(v), 202, f"{v:.1f}" if v else "0", "f-tick", "middle")
    f.swatch(x0, 224, "f-cell hot", f"where the values are: {lo:.2f} to {hi:.1f}")
    return f


def size_bars(r: dict) -> Fig:
    """The stored weights in each format, as bars to scale."""
    rows = r["rows"]
    f = Fig(720, 44 + 46 * len(rows), "Bytes of weights by format")
    x0, full = 150, 470
    biggest = rows[0]["stored_bytes"]
    for i, row in enumerate(rows):
        y = 20 + i * 46
        w = full * row["stored_bytes"] / biggest
        f.text(x0 - 12, y + 21, row["label"], "f-lbl small", "end")
        f.rect(x0, y, w, 32, "f-bar" if i else "f-bar ink")
        f.text(x0 + w + 10, y + 21, f"{row['stored_bytes'] / 2**30:.2f} GB", "f-lbl small")
    return f


def training_chart(qat: dict) -> Fig:
    """Two lines with a legend in the corner and the value written at every point."""
    rows = qat["rows"]
    f = charts.line_chart(
        "Accuracy after rounding, by when the rounding was applied",
        [f"{r['bits']} bits" for r in rows],
        [("rounded after training", [100 * r["after"] for r in rows], "a"),
         ("trained with rounding", [100 * r["during"] for r in rows], "b")],
        "% of choices that match the teacher", "bits per weight", end_labels=False)
    f.swatch(96, 226, "f-bar ink", "rounded after training")
    f.swatch(96, 248, "f-bar", "trained with rounding")
    return f


def clear_labels(f: Fig) -> Fig:
    """Give the value labels of a chart a white edge, so that a grid line behind one does not cut it."""
    edge = ' style="paint-order:stroke;stroke:var(--white);stroke-width:4px;stroke-linejoin:round"'
    f.o = [s.replace('class="f-tick strong"', 'class="f-tick strong"' + edge) for s in f.o]
    return f


# ------------------------------------------------------------------ what the build collects

def figures(result) -> dict:
    fmt = result("spark", CH, "02_number_formats")
    whole = result("spark", CH, "03_whole_model")
    cal = result("spark", CH, "04_calibrate")
    ms = result("spark", CH, "05_memory_and_speed")
    act = result("spark", CH, "06_activations")
    qat = result("spark", CH, "07_train_with_rounding")
    # 4 bits with one step per matrix is left out of the charts: it would dwarf every other bar.
    shown = [r for r in whole["rows"] if r["label"] != "4-bit, one step per matrix"]
    return {
        "c14_sizes": size_bars(ms),
        "c14_flow": flow("Writing a matrix in a few bits, and reading it back", [
            ("Find the range", "the largest weight of the row"),
            ("Divide it into levels", "step = range / levels"),
            ("Round to the nearest level", "a small integer per weight"),
            ("Read: multiply back", "integer * step")]),
        "c14_ladders": ladders(fmt),
        "c14_one_sided": one_sided(act),
        "c14_changed": clear_labels(charts.bar_chart(
            "Next-token choices that changed, by way of rounding the weights",
            ["none"] + [WAYS[r["label"]][0] for r in shown],
            [100 * whole["changed_32"]] + [100 * r["changed"] for r in shown],
            "% of choices changed", "bits and who shares a step (a: asymmetric)", fmt="{:.1f}")),
        "c14_perplexity": clear_labels(charts.bar_chart(
            "Perplexity by way of rounding the weights",
            ["16"] + [WAYS[r["label"]][0] for r in shown],
            [whole["base_perplexity"]] + [r["perplexity"] for r in shown],
            "perplexity (lower is better)", "bits and who shares a step (a: asymmetric)",
            fmt="{:.2f}")),
        "c14_calibrate": clear_labels(charts.bar_chart(
            "Choices changed at 4 and 3 bits, by how the clip was chosen",
            [f"{r['bits']}: {s}" for r, s in zip(cal["rows"], ["full", "no data", "calib."] * 2,
                                               strict=True)],
            [100 * r["changed"] for r in cal["rows"]],
            "% of choices changed", "bits: how the range was chosen", fmt="{:.1f}")),
        "c14_speed": clear_labels(charts.bar_chart(
            "Decode speed by the format the weights are held in",
            [r["label"].replace(" float", "").replace(" integer", " int") for r in ms["rows"]],
            [1000 / r["decode_ms"] for r in ms["rows"]],
            "tokens per second", "format of the weights", fmt="{:.0f}")),
        "c14_training": training_chart(qat),
    }


def animations(result) -> dict:
    one = result("spark", CH, "01_one_matrix")
    caps = snap_captions(one)
    return {"c14_snap": [(snap_frame(one, i), caps[i]) for i in range(7)]}


PANELS = {
    "c14_quantise": ("c14_flow", "code/14-smaller-weights/quant.py",
                     ("w = w.float()", "return (q - zero) * step"),
                     {1: ["peak = ", "low = ", "high = "], 2: ["step = "],
                      3: ["q = ", "zero = torch.round"], 4: ["return (q - zero) * step"]},
                     "code-wide"),
}

LISTINGS = {
    "c14_fp8": ("code/14-smaller-weights/quant.py", "fp8_round"),
    "c14_score": ("code/14-smaller-weights/evaluate.py", "score"),
    "c14_best_clip": ("code/14-smaller-weights/04_calibrate.py", "best_clip"),
    "c14_quant_linear": ("code/14-smaller-weights/quant.py", "QuantLinear"),
    "c14_integers": ("code/14-smaller-weights/06_activations.py",
                     ("qW, step_W, _ = quantise", "y_int = total")),
    "c14_straight": ("code/14-smaller-weights/07_train_with_rounding.py", "Student.forward"),
}

OUTPUTS = {
    "c14_one_matrix": ("spark", CH, "01_one_matrix"),
    "c14_formats": ("spark", CH, "02_number_formats"),
    "c14_whole": ("spark", CH, "03_whole_model"),
    "c14_calibrate": ("spark", CH, "04_calibrate"),
    "c14_speed": ("spark", CH, "05_memory_and_speed"),
    "c14_activations": ("spark", CH, "06_activations"),
    "c14_training": ("spark", CH, "07_train_with_rounding"),
}


def pct(v: float, digits: int = 1) -> str:
    return f"{100 * v:.{digits}f}"


def variables(result) -> dict:
    v: dict = {}
    one = result("spark", CH, "01_one_matrix")
    fmt = result("spark", CH, "02_number_formats")
    act = result("spark", CH, "06_activations")
    qat = result("spark", CH, "07_train_with_rounding")
    row = one["row"]
    peak = max(abs(x) for x in row)

    def pick(bits, per_channel, symmetric):
        return next(r for r in one["rows"] if (r["bits"], r["per_channel"], r["symmetric"])
                    == (bits, per_channel, symmetric))

    best = min(one["clips"], key=lambda r: r["output_error"])
    v["one"] = {
        "name": one["name"].replace("model.layers.", "layer ").replace(".mlp.", ", ").replace(
            ".self_attn.", ", "),
        "out": f"{one['shape'][0]:,}", "in": f"{one['shape'][1]:,}",
        "millions": f"{one['shape'][0] * one['shape'][1] / 1e6:.1f}",
        "typical": f"{one['typical']:.3f}", "matrix_peak": f"{one['matrix_peak']:.2f}",
        "peak_over_typical": f"{one['matrix_peak'] / one['typical']:.0f}",
        "row_min": f"{one['row_peak_min']:.2f}", "row_median": f"{one['row_peak_median']:.2f}",
        "row_peak": f"{peak:.2f}", "matrix_step4": f"{one['matrix_peak'] / 7:.3f}",
        "row_step4": f"{peak / 7:.3f}", "row_clip": f"{best_clip(row):g}",
        **{f"b{b}_{'row' if pc else 'matrix'}{'' if s else '_asym'}": {
            "weight": pct(pick(b, pc, s)["weight_error"]),
            "output": pct(pick(b, pc, s)["output_error"]),
            "levels": pick(b, pc, s)["levels_used"], "zeros": pct(pick(b, pc, s)["zeros"], 0)}
           for b in (8, 4) for pc in (False, True) for s in (True, False)},
        "best_clip": f"{best['clip']:g}", "best_clip_output": pct(best["output_error"]),
        "best_clip_weight": pct(best["weight_error"]),
        "best_weight_clip": f"{min(one['clips'], key=lambda r: r['weight_error'])['clip']:g}",
    }
    names = ("i8", "fp8_raw", "fp8")
    v["fmt"] = {
        "int8_levels": len(fmt["levels"]["int8"]), "fp8_levels": len(fmt["levels"]["fp8"]),
        "int8_low": sum(1 for x in fmt["levels"]["int8"] if x <= 1 / 16),
        "fp8_low": sum(1 for x in fmt["levels"]["fp8"] if x <= 1 / 16),
        "small_share": pct(fmt["band_share"][0], 0), "large_share": pct(fmt["band_share"][2], 1),
        **{n: {"error": pct(r["error"], 2), "zeros": pct(r["zeros"], 0),
               "small": pct(r["by_band"][0]), "medium": pct(r["by_band"][1]),
               "large": pct(r["by_band"][2], 2)}
           for n, r in zip(names, fmt["rows"], strict=True)},
    }
    for m in ("spark", "a100"):
        whole = result(m, CH, "03_whole_model")
        cal = result(m, CH, "04_calibrate")
        ms = result(m, CH, "05_memory_and_speed")
        v.setdefault("whole", {})[m] = {
            "tokens": whole["tokens"], "matrices": whole["matrices"],
            "in_blocks": f"{whole['weights_in_blocks'] / 1e9:.2f}",
            "all": f"{whole['weights'] / 1e9:.2f}",
            "share": pct(whole["weights_in_blocks"] / whole["weights"], 0),
            "rest": pct(1 - whole["weights_in_blocks"] / whole["weights"], 0),
            "base": f"{whole['base_perplexity']:.2f}", "ppl32": f"{whole['perplexity_32']:.2f}",
            "changed32": pct(whole["changed_32"]),
            **{WAYS[r["label"]][1]: {
                "ppl": f"{r['perplexity']:,.2f}" if r["perplexity"] < 1000
                else f"{r['perplexity']:,.0f}",
                "changed": pct(r["changed"]), "bits": f"{r['bits']:.2f}"} for r in whole["rows"]},
        }
        v.setdefault("cal", {})[m] = {
            "tokens": cal["calibration_tokens"],
            **{f"b{r['bits']}_{k}": {"ppl": f"{r['perplexity']:,.1f}" if r["perplexity"] < 1000
                                     else f"{r['perplexity']:,.0f}", "changed": pct(r["changed"]),
                                     "clip": f"{r['mean_clip']:.2f}"}
               for r, k in zip(cal["rows"], ("full", "nodata", "data") * 2, strict=True)},
        }
        rows = {FORMATS[r["label"]]: r for r in ms["rows"]}
        v.setdefault("speed", {})[m] = {
            "context": ms["context"], "steps": ms["steps"], "prefill_tokens": f"{ms['prefill_tokens']:,}",
            **{k: {"gb": f"{r['stored_bytes'] / 2**30:.2f}", "gpu_gb": f"{r['gpu_bytes'] / 2**30:.2f}",
                   "ms": f"{r['decode_ms']:.1f}", "tps": f"{1000 / r['decode_ms']:.0f}",
                   "prefill": f"{r['prefill_ms']:.0f}", "same": r["same_until"]}
               for k, r in rows.items()},
            "f16_over_f32": f"{rows['f32']['decode_ms'] / rows['f16']['decode_ms']:.2f}",
            "prefill_f16_over_f32": f"{rows['f32']['prefill_ms'] / rows['f16']['prefill_ms']:.1f}",
            "i8_slower": f"{rows['i8']['decode_ms'] / rows['f16']['decode_ms']:.1f}",
            "i4_slower": f"{rows['i4']['decode_ms'] / rows['f16']['decode_ms']:.1f}",
            "i8_saved": f"{(rows['f16']['stored_bytes'] - rows['i8']['stored_bytes']) / 2**30:.2f}",
            "i4_saved": f"{(rows['f16']['stored_bytes'] - rows['i4']['stored_bytes']) / 2**30:.2f}",
        }
    sided = {(t["bits"], t["symmetric"]): t for t in act["one_sided"]}
    v["act"] = {
        "layer": act["layer"], "tokens": act["tokens"],
        "low": f"{act['gate_range'][0]:.2f}", "high": f"{act['gate_range'][1]:.1f}",
        **{f"b{b}_{'sym' if s else 'asym'}": {"error": pct(t["error"], 2), "levels": t["levels_used"]}
           for (b, s), t in sided.items()},
        **{k: {"input": pct(r["input_error"], 2), "output": pct(r["output_error"], 2)}
           for k, r in zip(("call", "token", "static", "static_cut"), act["ranges"], strict=True)},
        "largest_total": f"{act['largest_total']:,}", "int_error": pct(act["int_error"], 1),
    }
    v["qat"] = {"float": pct(qat["float"]), "steps": f"{qat['train_steps']:,}",
                "extra": f"{qat['extra_steps']:,}",
                **{f"b{r['bits']}": {"after": pct(r["after"]), "during": pct(r["during"])}
                   for r in qat["rows"]}}
    return {"c14": v}
