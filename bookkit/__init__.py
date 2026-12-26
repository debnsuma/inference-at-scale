"""Build tools for the book: theme, figures, charts and code listings.

Nothing here imports torch. The book is built from the source files and the
result files that the scripts wrote, so it can be built on any laptop.
"""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def code_root() -> Path | None:
    """The code lives in its own repository, checked out beside this one as <book>-code,
    or wherever CODE_DIR points. None means the code is still inside this repository."""
    given = os.environ.get("CODE_DIR")
    root = Path(given).resolve() if given else ROOT.parent / f"{ROOT.name}-code"
    return root if root.is_dir() else None


def shown(text: str) -> str:
    """A path or command as the reader of the code repository would type it."""
    return text.replace("code/", "") if code_root() else text


def source_file(path: str) -> Path:
    """Where a source file named in a chapter module really is."""
    root = code_root()
    return root / path.removeprefix("code/") if root else ROOT / path


def results_root() -> Path:
    return (code_root() or ROOT) / "results"
