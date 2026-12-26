"""Step-through animations: a short sequence of figures the reader can play or step through.

Each frame is an ordinary Fig with a one-line caption. On the web page one frame shows at a
time, with Back, Play and Next controls. In the PDF every frame is printed, in order, with
its caption, so nothing is lost on paper.
"""

from __future__ import annotations

from html import escape

from bookkit.svg import Fig


def player(frames: list[tuple[Fig, str]], interval_ms: int = 1600) -> str:
    """HTML for an animation. Every frame must have the same size, so the page does not jump."""
    if len(frames) < 2:
        raise ValueError("an animation needs at least two frames")
    sizes = {(fig.w, fig.h) for fig, _ in frames}
    if len(sizes) != 1:
        raise ValueError(f"animation frames differ in size: {sorted(sizes)}")
    shown = []
    for i, (fig, caption) in enumerate(frames):
        cls = "ias-frame active" if i == 0 else "ias-frame"
        shown.append(f'<div class="{cls}" data-caption="{escape(caption)}">{fig.inline()}'
                     f'<p class="ias-framecap-print">{i + 1}. {escape(caption)}</p></div>')
    controls = ('<div class="ias-controls">'
                '<button type="button" data-act="back" aria-label="Previous frame">Back</button>'
                '<button type="button" data-act="play" aria-label="Play the animation">Play</button>'
                '<button type="button" data-act="next" aria-label="Next frame">Next</button>'
                f'<span class="ias-count">1 / {len(frames)}</span>'
                f'<span class="ias-framecap">{escape(frames[0][1])}</span></div>')
    return ('<p class="ias-hint">Press Play, or use Back and Next to go one step at a time.</p>'
            f'<div class="ias-card ias-anim" data-interval="{interval_ms}">'
            f'<div class="ias-frames">{"".join(shown)}</div>{controls}</div>')
