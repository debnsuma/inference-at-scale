"""Code listings read from the real source files, coloured, and linked to figure blocks."""

from __future__ import annotations

import ast
import re
from html import escape

from pygments.lexers import PythonLexer
from pygments.token import Comment, Keyword, Name, Number, Operator, String

from bookkit import shown, source_file
from bookkit.theme import DIMS


class ListingError(Exception):
    """The book refers to code that is no longer there. Fix the reference, then rebuild."""


def find_scope(path: str, scope) -> tuple[int, int]:
    """First and last line (1-based) of a function, a Class.method, or a (start, end) text pair."""
    lines = source_file(path).read_text().splitlines()
    if isinstance(scope, tuple):
        try:
            a = next(i for i, text in enumerate(lines) if scope[0] in text)
            b = next(i for i in range(len(lines) - 1, -1, -1) if scope[1] in lines[i])
        except StopIteration:
            raise ListingError(f"{path}: cannot find {scope!r}") from None
        return a + 1, b + 1
    nodes = ast.parse("\n".join(lines)).body
    node = None
    for part in scope.split("."):
        node = next((n for n in nodes if getattr(n, "name", None) == part), None)
        if node is None:
            raise ListingError(f"{path}: no {scope}")
        nodes = node.body
    first = node.lineno
    doc = node.body[0]
    if isinstance(doc, ast.Expr) and isinstance(getattr(doc, "value", None), ast.Constant) \
            and isinstance(doc.value.value, str):
        first = doc.end_lineno + 1  # skip the docstring: the book's text plays that role
    else:
        first = node.body[0].lineno
    return first, node.end_lineno


def _css_class(tok) -> str:
    if tok in Comment:
        return "com"
    if tok in String:
        return "str"
    if tok in Number:
        return "num"
    if tok in Keyword or tok in Operator.Word:
        return "kw"
    if tok in Name.Builtin.Pseudo:
        return "self"
    if tok in Name.Function or tok in Name.Class or tok in Name.Builtin or tok in Name.Decorator:
        return "fn"
    return ""


_SHAPE = re.compile(r"\(([A-Za-z0-9_ ,]+)\)")


def _colour_shapes(comment: str) -> str:
    """Inside a comment, give each dimension letter of a shape like (B, H, S, d) its colour."""
    def repl(m):
        parts = [p.strip() for p in m.group(1).split(",")]
        if len(parts) < 2:
            return escape(m.group(0))
        out = [f'<span class="dim-{p}">{p}</span>' if p in DIMS else escape(p) for p in parts]
        return "(" + ", ".join(out) + ")"
    pieces, last = [], 0
    for m in _SHAPE.finditer(comment):
        pieces.append(escape(comment[last:m.start()]))
        pieces.append(repl(m))
        last = m.end()
    pieces.append(escape(comment[last:]))
    return "".join(pieces)


def highlight(code: str) -> list[str]:
    """One HTML string per source line."""
    lines, current = [], []
    for tok, value in PythonLexer(stripnl=False, ensurenl=False).get_tokens(code):
        cls = _css_class(tok)
        for i, piece in enumerate(value.split("\n")):
            if i:
                lines.append("".join(current))
                current = []
            if not piece:
                continue
            body = _colour_shapes(piece) if cls == "com" else escape(piece)
            current.append(f'<span class="t-{cls}">{body}</span>' if cls else body)
    lines.append("".join(current))
    return lines


def listing(path: str, scope, steps: dict[int, list[str]] | None = None) -> str:
    """HTML for one listing. `steps` maps a figure block number to text that marks its lines."""
    first, last = find_scope(path, scope)
    source = source_file(path).read_text().splitlines()[first - 1:last]
    indent = min(len(s) - len(s.lstrip()) for s in source if s.strip())
    source = [s[indent:] for s in source]
    marked = []
    for text in source:
        step = 0
        for n, needles in (steps or {}).items():
            if text.strip() and any(needle in text for needle in needles):
                step = n
                break
        marked.append(step)
    missing = [n for n in (steps or {}) if n not in marked]
    if missing:
        raise ListingError(f"{path} {scope}: no line found for block {missing}")
    rows = []
    for offset, (html_line, step) in enumerate(zip(highlight("\n".join(source)), marked,
                                                   strict=True)):
        tag = f'<span class="ias-tag">{step}</span>' if step else '<span class="ias-tag none"></span>'
        rows.append(f'<div class="ias-line" data-step="{step}" tabindex="{0 if step else -1}">'
                    f'<span class="ias-ln">{first + offset}</span>{tag}'
                    f'<span class="ias-src">{html_line or " "}</span></div>')
    name = scope if isinstance(scope, str) else f"lines {first} to {last}"
    widest = max(len(text) for text in source)  # the listing sets its type so this line fits
    return (f'<div class="ias-card ias-code"><div class="ias-cap"><span>{escape(shown(path))}</span>'
            f'<span class="ias-scope">{escape(name)}</span></div>'
            f'<div class="ias-listing" style="--cols: {max(widest, 40)}">{"".join(rows)}</div></div>')


def panel(figure_svg: str, path: str, scope, steps: dict[int, list[str]], layout="") -> str:
    """A figure and its code side by side. Selecting a block highlights its lines, and back."""
    cls = f"ias-panel {layout}".strip()
    # Anything the reader is asked to do goes above the figure. The caption stays below it.
    return ('<p class="ias-hint">Select a numbered block or a line of code to see its counterpart.</p>'
            f'<div class="{cls}"><div class="ias-card ias-fig">{figure_svg}</div>'
            f'{listing(path, scope, steps)}</div>')


FIT_LIMIT = 118  # the longest line a card shrinks its type for


def terminal(command: str, output: str, where: str, clip: tuple[str, str] | None = None) -> str:
    """A command and what it printed on a real machine. clip=(first, last) keeps only the lines
    from the one containing `first` to the one containing `last`."""
    lines = output.rstrip("\n").splitlines()
    if clip:
        try:
            a = next(i for i, text in enumerate(lines) if clip[0] in text)
            b = next(i for i in range(len(lines) - 1, -1, -1) if clip[1] in lines[i])
        except StopIteration:
            raise ListingError(f"{command}: output has no line with {clip!r}") from None
        lines = lines[a:b + 1]
    body = escape("\n".join(lines))
    # The card sets its type so that its widest line fits, down to a smallest size. Lines
    # longer than FIT_LIMIT characters are prose, and wrap.
    widest = max((len(text) for text in lines if len(text) <= FIT_LIMIT), default=0)
    fit = f' style="--cols: {max(widest, 60)}"'
    return (f'<div class="ias-card ias-term"><div class="ias-cap"><span>$ {escape(shown(command))}</span>'
            f'<span class="ias-scope">{escape(where)}</span></div><pre{fit}>{body}</pre></div>')
