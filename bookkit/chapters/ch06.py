"""Chapter 6, a smaller cache per token: figures, animations, panels and numbers."""

from __future__ import annotations

from bookkit import charts
from bookkit.figures import flow
from bookkit.svg import Fig

CH = "06-smaller-cache"
SHORT = {"16-bit, rotated": "16 rot", "8-bit": "8", "8-bit, rotated": "8 rot", "4-bit": "4",
         "4-bit, rotated": "4 rot", "keys 8, values 4, rotated": "K8 V4 rot"}


KEYS = {"16-bit, rotated": "b16r", "8-bit": "b8", "8-bit, rotated": "b8r", "4-bit": "b4",
        "4-bit, rotated": "b4r", "keys 8, values 4, rotated": "k8v4"}


# ------------------------------------------------------------------ drawings

def levers(heads: dict) -> Fig:
    """Chapter 2's formula again, with the two factors this chapter shrinks picked out."""
    parts = [("2", None, "K and V", False), (str(heads["layers"]), "L", "layers", False),
             (str(heads["kv_heads"]), "H", "KV heads", True),
             (str(heads["head_dim"]), "d", "values per head", False),
             ("S", "S", "tokens so far", False), ("2", None, "bytes per value", True)]
    bw, gap, x0 = 96, 24, 14
    f = Fig(x0 * 2 + len(parts) * bw + (len(parts) - 1) * gap, 176,
            "The KV cache formula, with the two factors this chapter reduces")
    for i, (value, dim, caption, hot) in enumerate(parts):
        x = x0 + i * (bw + gap)
        f.rect(x, 34, bw, 62, "f-chip hot" if hot else "f-box")
        if dim:
            for ya in (34, 96):
                f.line(x, ya, x + bw, ya, f"f-edge e{dim}")
            f.text(x + bw / 2, 24, "H_kv" if dim == "H" else dim, f"f-dim d{dim}", "middle")
        f.text(x + bw / 2, 73, value, "f-lbl big", "middle")
        f.text(x + bw / 2, 114, caption, "f-lbl small", "middle")
        if hot:
            f.wire([(x + bw / 2, 150), (x + bw / 2, 122)])
        if i < len(parts) - 1:
            f.text(x + bw + gap / 2, 72, "*", "f-lbl big", "middle")
    f.text(x0 + 2 * (bw + gap) + bw / 2, 166, "share heads", "f-lbl small", "middle")
    f.text(x0 + 5 * (bw + gap) + bw / 2, 166, "use fewer bits", "f-lbl small", "middle")
    return f


def sharing(H: int, H_kv: int, note: str = "") -> Fig:
    """H query heads on top, H_kv key/value heads below, a wire from each reader to what
    it reads, and the stored cache drawn to scale at the bottom."""
    W, x0, plot = 720, 150, 540
    slot = plot / H
    bw = min(46.0, slot * 0.74)
    G = H // H_kv
    f = Fig(W, 318, f"{H} query heads reading {H_kv} key and value heads")
    yq, yk, bh = 34, 150, 34

    f.text(16, yq + 15, "query heads", "f-lbl small")
    f.text(16, yq + 33, f"H = {H}", "f-dim dH")
    f.text(16, yk + 15, "key/value heads", "f-lbl small")
    f.text(16, yk + 33, f"H_kv = {H_kv}", "f-dim dH")

    for j in range(H_kv):
        centre = x0 + (j * G + G / 2) * slot  # under the middle of its group
        for g in range(G):
            hx = x0 + (j * G + g + 0.5) * slot
            f.wire([(hx, yq + bh), (centre + (g - (G - 1) / 2) * min(8, bw / G), yk - 1)])
        f.rect(centre - bw / 2, yk, bw, bh, "f-chip hot")
        f.text(centre, yk + 22, f"kv{j}", "f-mono", "middle")
    for h in range(H):
        hx = x0 + (h + 0.5) * slot
        f.rect(hx - bw / 2, yq, bw, bh, "f-chip")
        f.text(hx, yq + 22, f"q{h}", "f-mono", "middle")

    # What is stored per token, to scale: one cell per key/value head, the rest saved.
    yc = 236
    f.text(16, yc + 15, "stored per token", "f-lbl small")
    f.text(16, yc + 33, "in each layer", "f-lbl small mute")
    f.rect(x0, yc, plot, 30, "f-chip ghost")
    for j in range(H_kv):
        f.rect(x0 + j * slot, yc, slot, 30, "f-cell hot")
    f.rect(x0, yc, H_kv * slot, 30, "f-chip ghost")
    f.text(x0, yc + 54, note or f"{H_kv} of {H} key and value vectors", "f-lbl small")
    return f


def rotate_frame(r: dict, step: int) -> Fig:
    """One real key, entry by entry: as it is, on a 4-bit grid, rotated, and on the grid again."""
    plain, rot = trial(r, 4, False), trial(r, 4, True)
    x, n = r["vector"], len(r["vector"])
    zoom = step == 7  # the last frame looks closely at the small entries
    top = (12 * r["median_magnitude"] if zoom else max(abs(v) for v in x)) * 1.04
    W, x0, x1, mid, half = 720, 70, 710, 176, 124
    slot = (x1 - x0) / n
    f = Fig(W, 340, "A key vector being rotated and then quantised to 4 bits")

    def y(v):  # entries beyond the scale are cut off at the edge of the plot
        return mid - half * max(-1.0, min(1.0, v / top))

    def bars(values, cls, width):
        for i, v in enumerate(values):
            yv = y(v)
            f.rect(x0 + i * slot + (slot - width) / 2, min(mid, yv), width,
                   max(abs(yv - mid), 0.6), cls)

    def grid(q_step):
        for k in range(-7, 8):
            if k and abs(k * q_step) <= top:
                f.line(x0, y(k * q_step), x1, y(k * q_step), "f-rule")

    stage = [("x: one key, as the model wrote it", x, None, "f-tag"),
             ("x on a 4-bit grid", x, plain, "f-tag"),
             ("what 4 bits keep of x", plain["stored"], plain, "f-cell hot"),
             ("x * R: the same key, rotated", rot["turned"], None, "f-tag"),
             ("x * R on a 4-bit grid", rot["turned"], rot, "f-tag"),
             ("what 4 bits keep of x * R", rot["stored"], rot, "f-cell hot"),
             ("rotated back: stored against original", rot["restored"], None, "f-cell hot"),
             ("the same, enlarged", rot["restored"], None, "f-cell hot"),
             ][step]
    title, values, gridded, cls = stage

    f.rect(x0, mid - half - 6, x1 - x0, 2 * half + 12, "f-box soft")
    if gridded:
        grid(gridded["step"])
    f.line(x0, mid, x1, mid, "f-axis")
    for v in (top / 1.04, 0, -top / 1.04):
        f.text(x0 - 8, y(v) + 4, f"{v:.0f}", "f-tick", "end")
    bars(values, cls, slot * 0.78)
    if step >= 6:
        bars(x, "f-tag", slot * 0.26)  # the original, as a thin dark core inside each bar

    f.tag(x0, 8, title)
    right = ["", f"15 levels, {plain['step']:.1f} apart",
             f"{plain['zeros']} of {n} entries stored as 0",
             f"largest entry {max(abs(v) for v in rot['turned']):.0f}, was "
             f"{max(abs(v) for v in x):.0f}",
             f"15 levels, {rot['step']:.1f} apart",
             f"{rot['zeros']} of {n} entries stored as 0",
             f"error {rot['error']:.0%} of the key's length",
             "dark core: the original entry"][step]
    f.text(x1, 22, right, "f-lbl small", "end")
    f.text((x0 + x1) / 2, 330, f"the {n} entries of the vector, in order", "f-tick", "middle")
    return f


def rotate_captions(r: dict) -> list[str]:
    plain, rot = trial(r, 4, False), trial(r, 4, True)
    n = len(r["vector"])
    return [
        "A real key. Two entries tower over the rest, which barely show at this scale.",
        "Fifteen levels must reach the largest entry, so neighbouring levels are far apart.",
        f"Every entry snaps to its nearest level: {plain['zeros']} of {n} snap to zero.",
        "Multiply by a random orthogonal matrix. The length is the same, spread over all entries.",
        "The largest entry is now much smaller, so the fifteen levels sit closer together.",
        f"Snap again. Only {rot['zeros']} of {n} entries are stored as zero.",
        "Rotate back. At this scale the stored key looks right: the two tall entries return.",
        "Enlarged, with the tall entries cut off: each small entry is off by about its own size.",
    ]


def layer_strip(r: dict) -> Fig:
    """The layers of the hybrid model in order: which keep a growing cache, which a fixed state."""
    kinds = r["kinds"]
    n, x0, cw = r["layers"], 30, 27
    f = Fig(720, 214, "Layers that keep a per-token cache and layers that keep a fixed state")
    f.text(x0, 24, f"the {n} layers, from first to last", "f-lbl small mute")
    for i, kind in enumerate(kinds):
        f.rect(x0 + i * cw, 36, cw - 3, 46, "f-cell hot" if kind == "full_attention" else "f-cell")
        f.rect(x0 + i * cw, 36, cw - 3, 46, "f-chip ghost")
        f.text(x0 + i * cw + (cw - 3) / 2, 98, i, "f-tick", "middle")
    grow_kb = r["per_token_bytes"] / 1024
    fixed_mb = r["fixed_bytes"] / 2**20
    f.swatch(x0, 136, "f-cell hot",
             f"{r['count']['full_attention']} attention layers: a K and V row per token, "
             f"{grow_kb:.0f} KB per token in all")
    f.swatch(x0, 164, "f-cell",
             f"{r['count']['linear_attention']} recurrent layers: one fixed state each, "
             f"{fixed_mb:.1f} MB in all, at any length")
    f.text(x0, 198, f"Below about {r['break_even_tokens']:,.0f} tokens the fixed states cost more "
           "than the rows they replace.", "f-lbl small mute")
    return f


def percent_chart(title, xlabels, values, ylabel, xlabel) -> Fig:
    """A bar chart of percentages. The axis is marked up to 100 and the plot is a little
    taller than that, so that the label of a bar near 100 has room above it."""
    w, h, top = 600, 320, 112
    f = Fig(w, h, title)
    x0, x1, y0, y1 = 66, w - 24, h - 56, 34
    for v in (0, 25, 50, 75, 100):
        y = y0 - (y0 - y1) * v / top
        f.line(x0, y, x1, y, "f-rule")
        f.text(x0 - 8, y + 4, v, "f-tick", "end")
    f.line(x0, y0, x1, y0, "f-axis")
    f.text(x0 - 46, 16, ylabel, "f-tick")
    f.text((x0 + x1) / 2, h - 10, xlabel, "f-tick", "middle")
    slot = (x1 - x0) / len(values)
    for i, (lab, v) in enumerate(zip(xlabels, values, strict=True)):
        bh = (y0 - y1) * v / top
        bx = x0 + i * slot + slot * 0.22
        f.rect(bx, y0 - bh, slot * 0.56, bh, "f-bar")
        f.text(bx + slot * 0.28, y0 - bh - 7, f"{v:.0f}", "f-tick strong", "middle")
        f.text(bx + slot * 0.28, y0 + 18, lab, "f-tick", "middle")
    return f


def legend_chart(title, xlabels, series, ylabel, xlabel, names) -> Fig:
    """A line chart with a legend in the corner in place of labels at the line ends."""
    f = charts.line_chart(title, xlabels, series, ylabel, xlabel, end_labels=False)
    for i, (name, cls) in enumerate(names):
        f.swatch(f.w - 190, 48 + i * 22, cls, name)
    return f


# ------------------------------------------------------------------ what the build collects

def trial(out: dict, bits: int, rotate: bool) -> dict:
    return next(t for t in out["trials"] if t["bits"] == bits and t["rotate"] == rotate)


def layer_mean(out: dict, kind: str, field: str) -> float:
    return sum(s[kind][field] for s in out["layers"]) / len(out["layers"])


def figures(result) -> dict:
    tiny = result("spark", CH, "01_shared_heads")
    heads = result("spark", CH, "02_real_model_heads")
    out = result("spark", CH, "03_key_outliers")
    q = result("spark", CH, "04_quantise_cache")
    gen = result("spark", CH, "05_generate")
    cap = result("spark", CH, "06_capacity")
    hyb = result("spark", CH, "07_recurrent_state")
    layers = out["layers"]
    at = cap["contexts"].index(4096)
    return {
        "c06_levers": levers(heads),
        "c06_grouped_flow": flow("One decode step of grouped-query attention", [
            ("Project the new token", "q for H heads, k and v for H_kv"),
            ("Append k and v to the cache", "H_kv rows per layer, not H"),
            ("Group the query heads", "g = H / H_kv readers per K, V head"),
            ("Score, mask and blend", "each query head keeps its own output"),
            ("Join the heads", "H outputs side by side, then W_O")]),
        "c06_tiny_cache": charts.bar_chart(
            "Cache of the small model as key and value heads are shared",
            [f"H_kv = {r['kv_heads']}" for r in tiny["rows"]],
            [r["cache_bytes"] / 1024 for r in tiny["rows"]],
            f"KB of cache after {tiny['tokens']} tokens", "key and value heads (8 query heads)"),
        "c06_outliers": legend_chart(
            "Largest entry of a vector over its typical entry, layer by layer",
            [str(s["layer"]) if s["layer"] % 3 == 0 else "" for s in layers],
            [("keys", [s["K"]["peak_over_typical"] for s in layers], "a"),
             ("values", [s["V"]["peak_over_typical"] for s in layers], "b")],
            "largest entry / typical entry", "layer",
            [("keys", "f-bar ink"), ("values", "f-bar")]),
        "c06_attention": charts.bar_chart(
            "Share of attention that moved, by storage format",
            [SHORT[r["label"]] for r in q["rows"]],
            [100 * r["attention_moved"] for r in q["rows"]],
            "% of attention moved", "bits per value (rot: rotated before quantising)",
            fmt="{:.1f}"),
        "c06_choices": percent_chart(
            "Next-token choices that agree with the 16-bit cache",
            [SHORT[r["label"]] for r in gen["rows"]],
            [100 * r["choices_kept"] for r in gen["rows"]],
            "% of choices kept", "bits per value (rot: rotated before quantising)"),
        "c06_users": charts.bar_chart(
            "Users that fit at 4,096 tokens of context, by cache format",
            ["16, a head each", "16, shared", "8", "K8 V4", "4"],
            [f["users"][at] for f in cap["formats"]],
            "users that fit", "bits per value",
            fmt="{:,.0f}"),
        "c06_hybrid": layer_strip(hyb),
    }


def animations(result) -> dict:
    out = result("spark", CH, "03_key_outliers")
    H = 8
    share_caps = {
        8: "Multi-head attention: every query head has a key/value head of its own.",
        4: "Grouped-query attention: two query heads read each key/value head. Half the cache.",
        2: "Four query heads read each key/value head. A quarter of the cache.",
        1: "Multi-query attention: all eight read the same one. An eighth of the cache.",
    }
    caps = rotate_captions(out)
    return {
        "c06_share": [(sharing(H, kv), share_caps[kv]) for kv in (8, 4, 2, 1)],
        "c06_rotate": [(rotate_frame(out, i), caps[i]) for i in range(8)],
    }


PANELS = {
    "c06_grouped": ("c06_grouped_flow", "code/06-smaller-cache/gqa.py", "GroupedAttention.forward",
                    {1: ["self.W_q(x)", "self.W_k(x)", "self.W_v(x)", "q = q.transpose",
                         "k = k.transpose", "v = v.transpose"],
                     2: ["cache is not None", "torch.cat", "S = k.shape"],
                     3: ["q = q.reshape", "keys = k.unsqueeze", "values = v.unsqueeze"],
                     4: ["scores = q @", "future = ", "scores.masked_fill_", "weights =",
                         "out = weights"],
                     5: ["out = out.flatten", "out = out.reshape", "return self.W_o"]},
                    "code-wide"),
}

LISTINGS = {
    "c06_quantise": ("code/06-smaller-cache/kvquant.py", "quantise"),
    "c06_dequantise": ("code/06-smaller-cache/kvquant.py", "dequantise"),
    "c06_rotation": ("code/06-smaller-cache/kvquant.py", "random_rotation"),
    "c06_write_read": ("code/06-smaller-cache/kvquant.py",
                       ("def write(self, rows", "return x.to(dtype)")),
    "c06_decode": ("code/06-smaller-cache/05_generate.py", "decode"),
    "c06_wipe": ("code/06-smaller-cache/02_real_model_heads.py", "head_outputs"),
    "c06_attention_with": ("code/06-smaller-cache/04_quantise_cache.py", "attention_with"),
}

OUTPUTS = {
    "c06_shared_heads": ("spark", CH, "01_shared_heads"),
    "c06_real_heads": ("spark", CH, "02_real_model_heads"),
    "c06_outliers": ("spark", CH, "03_key_outliers"),
    "c06_quantise": ("spark", CH, "04_quantise_cache"),
    "c06_generate": ("spark", CH, "05_generate"),
    "c06_capacity": ("spark", CH, "06_capacity"),
    "c06_recurrent": ("spark", CH, "07_recurrent_state"),
}


def gap(v: float) -> str:
    return "0" if v == 0 else f"{v:.0e}"


def variables(result) -> dict:
    v: dict = {}
    tiny = result("spark", CH, "01_shared_heads")
    heads = result("spark", CH, "02_real_model_heads")
    out = result("spark", CH, "03_key_outliers")
    hyb = result("spark", CH, "07_recurrent_state")
    plain4, rot4 = trial(out, 4, False), trial(out, 4, True)
    plain8, rot8 = trial(out, 8, False), trial(out, 8, True)
    by_kv = {r["kv_heads"]: r for r in tiny["rows"]}
    v["tiny"] = {
        "heads": tiny["heads"], "tokens": tiny["tokens"],
        **{f"kb{k}": f"{r['cache_bytes'] / 1024:.0f}" for k, r in by_kv.items()},
        "ratio": by_kv[8]["cache_bytes"] // by_kv[1]["cache_bytes"],
        "gap_full": gap(tiny["gap_full"]), "gap_tied": gap(tiny["gap_tied"]),
    }
    v["real"] = {
        "heads": heads["heads"], "kv_heads": heads["kv_heads"], "head_dim": heads["head_dim"],
        "group": heads["heads"] // heads["kv_heads"], "layers": heads["layers"],
        "q_out": f"{heads['proj_outputs']['q']:,}", "k_out": f"{heads['proj_outputs']['k']:,}",
        "tokens": heads["tokens"], "mb": f"{heads['cache_bytes'] / 2**20:.0f}",
        "unshared_mb": f"{heads['unshared_bytes'] / 2**20:.0f}",
        "kb": f"{heads['cache_bytes'] / heads['tokens'] / 1024:.0f}",
    }
    v["out"] = {
        "tokens": out["tokens"],
        "k_peak": f"{layer_mean(out, 'K', 'peak_over_typical'):.0f}",
        "v_peak": f"{layer_mean(out, 'V', 'peak_over_typical'):.0f}",
        "k_top2": f"{100 * layer_mean(out, 'K', 'top2_energy'):.0f}",
        "v_top2": f"{100 * layer_mean(out, 'V', 'top2_energy'):.0f}",
        "k0_peak": f"{out['layers'][0]['K']['peak_over_typical']:.0f}",
        "k0_top2": f"{100 * out['layers'][0]['K']['top2_energy']:.0f}",
        "largest": f"{abs(out['largest'][0]):.0f}", "second": f"{abs(out['largest'][1]):.0f}",
        "median": f"{out['median_magnitude']:.1f}", "d": out["head_dim"],
        "step4": f"{plain4['step']:.1f}", "zeros4": plain4["zeros"],
        "err4": f"{100 * plain4['error']:.0f}", "levels4": plain4["levels_used"],
        "step4r": f"{rot4['step']:.1f}", "zeros4r": rot4["zeros"],
        "err4r": f"{100 * rot4['error']:.0f}", "levels4r": rot4["levels_used"],
        "peak4r": f"{rot4['peak_over_typical']:.0f}",
        "step8": f"{plain8['step']:.1f}", "zeros8": plain8["zeros"],
        "err8": f"{100 * plain8['error']:.1f}", "err8r": f"{100 * rot8['error']:.1f}",
        "dot": f"{out['dot']:,.0f}", "dot_rotated": f"{out['dot_rotated']:,.0f}",
    }
    for m in ("spark", "a100"):
        q = result(m, CH, "04_quantise_cache")
        gen = result(m, CH, "05_generate")
        cap = result(m, CH, "06_capacity")
        both = {r["label"]: r | g for r, g in zip(q["rows"], gen["rows"], strict=True)
                if r["label"] == g["label"]}
        assert len(both) == len(q["rows"])
        v.setdefault("q", {})[m] = {
            "cache_tokens": q["tokens"], "tokens": gen["tokens"], "prompts": len(gen["prompts"]),
            "kb16": f"{q['bytes_per_token_16'] / 1024:.0f}",
            **{KEYS[label]: {
                "kb": f"{r['bytes_per_token'] / 1024:.1f}",
                "smaller": f"{q['bytes_per_token_16'] / r['bytes_per_token']:.2f}",
                "key_err": f"{100 * r['key_error']:.1f}",
                "value_err": f"{100 * r['value_error']:.1f}",
                "moved": f"{100 * r['attention_moved']:.1f}",
                "until": ", ".join(str(n) for n in r["same_until"]),
                "until_min": min(r["same_until"]), "until_max": max(r["same_until"]),
                "kept": f"{100 * r['choices_kept']:.0f}"} for label, r in both.items()},
        }
        fmts = dict(zip(("unshared", "shared", "b8", "k8v4", "b4"), cap["formats"], strict=True))
        base = fmts["shared"]["bytes_per_token"]
        v.setdefault("cap", {})[m] = {
            "decode_ms": f"{cap['decode_ms']:.0f}", "tokens": f"{cap['tokens']:,}",
            **{name: {"kb": f"{f['bytes_per_token'] / 1024:.1f}",
                      "smaller": f"{base / f['bytes_per_token']:.2f}",
                      "read_ms": "" if f["read_ms"] is None else f"{f['read_ms']:.1f}",
                      **{f"u{c}": f"{u:,}" for c, u in zip(cap["contexts"], f["users"],
                                                           strict=True)}}
               for name, f in fmts.items()},
            "gain_k8v4": f"{fmts['k8v4']['users'][1] / fmts['shared']['users'][1]:.1f}",
            "gain_all": f"{fmts['k8v4']['users'][1] / fmts['unshared']['users'][1]:.1f}",
        }
    v["hyb"] = {
        "model": hyb["model"], "layers": hyb["layers"],
        "attention": hyb["count"]["full_attention"], "recurrent": hyb["count"]["linear_attention"],
        "every": hyb["layers"] // hyb["count"]["full_attention"],
        "heads": hyb["heads"], "kv_heads": hyb["kv_heads"], "head_dim": hyb["head_dim"],
        "per_token_kb": f"{hyb['per_token_bytes'] / 1024:.0f}",
        "fixed_mb": f"{hyb['fixed_bytes'] / 2**20:.1f}",
        "all_kb": f"{hyb['all_attention_per_token_bytes'] / 1024:.0f}",
        "break_even": f"{hyb['break_even_tokens']:,.0f}",
        **{f"mb{r['tokens']}": f"{(r['attention_bytes'] + r['recurrent_bytes']) / 2**20:.1f}"
           for r in hyb["rows"]},
    }
    return {"c06": v}
