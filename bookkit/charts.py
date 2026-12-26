"""Charts drawn from result files, in the same style as the diagrams."""

from __future__ import annotations

import math

from bookkit.svg import Fig


def nice_max(v: float) -> float:
    step = 10 ** math.floor(math.log10(v))
    for m in (1, 1.5, 2, 3, 4, 5, 6, 8, 10):
        if v <= m * step:
            return m * step
    return 10 * step


def _frame(label, ylabel, xlabel, ymax, w=600, h=320):
    f = Fig(w, h, label)
    x0, x1, y0, y1 = 66, w - 24, h - 56, 46  # room above the tallest bar for its value
    for i in range(5):
        v = ymax * i / 4
        y = y0 - (y0 - y1) * i / 4
        f.line(x0, y, x1, y, "f-rule")
        f.text(x0 - 8, y + 4, f"{v:g}", "f-tick", "end")
    f.line(x0, y0, x1, y0, "f-axis")
    f.text(x0 - 46, 16, ylabel, "f-tick")
    f.text((x0 + x1) / 2, h - 10, xlabel, "f-tick", "middle")
    return f, (x0, x1, y0, y1)


def line_chart(label, xlabels, series, ylabel, xlabel, unit="ms", fmt="{:.0f}", end_labels=True):
    """series: list of (name, values, 'a' or 'b'). The x axis is categorical."""
    ymax = nice_max(max(max(v) for _, v, _ in series))
    f, (x0, x1, y0, y1) = _frame(label, ylabel, xlabel, ymax)
    xs = [x0 + 30 + i * (x1 - x0 - 60) / (len(xlabels) - 1) for i in range(len(xlabels))]
    for x, lab in zip(xs, xlabels, strict=True):
        f.text(x, y0 + 18, lab, "f-tick", "middle")
    for name, values, cls in series:
        ys = [y0 - (y0 - y1) * v / ymax for v in values]
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys, strict=True))
        f.o.append(f'<polyline points="{pts}" class="f-series {cls}"/>')
        for x, y in zip(xs, ys, strict=True):
            f.o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" class="f-dot {cls}"/>')
        if end_labels:
            f.text(xs[-1] - 10, ys[-1] - 12, f"{name}: {fmt.format(values[-1])} {unit}", "f-tick strong", "end")
    return f


def bar_chart(label, xlabels, values, ylabel, xlabel, fmt="{:.0f}"):
    ymax = nice_max(max(values))
    f, (x0, x1, y0, y1) = _frame(label, ylabel, xlabel, ymax)
    slot = (x1 - x0) / len(values)
    for i, (lab, v) in enumerate(zip(xlabels, values, strict=True)):
        bh = (y0 - y1) * v / ymax
        bx = x0 + i * slot + slot * 0.22
        f.rect(bx, y0 - bh, slot * 0.56, bh, "f-bar")
        f.text(bx + slot * 0.28, y0 - bh - 7, fmt.format(v), "f-tick strong", "middle")
        f.text(bx + slot * 0.28, y0 + 18, lab, "f-tick", "middle")
    return f
