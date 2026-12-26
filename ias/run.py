"""Run a script and keep a copy of everything it prints.

    uv run python -m ias.run code/<chapter>/<script>.py [arguments]

The copy goes to results/<machine>/<chapter>/<script>.txt. The book shows these files, so the
output printed on its pages is the output of a real run.
"""

import runpy
import sys
from pathlib import Path

from ias import RESULTS, machine_tag


class Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, text):
        for stream in self.streams:
            stream.write(text)

    def flush(self):
        for stream in self.streams:
            stream.flush()


def main() -> None:
    script = Path(sys.argv[1]).resolve()
    copy = RESULTS / machine_tag() / script.parent.name / f"{script.stem}.txt"
    copy.parent.mkdir(parents=True, exist_ok=True)
    sys.argv = sys.argv[1:]  # the script sees its own name and arguments
    sys.path.insert(0, str(script.parent))  # and can import the files beside it
    screen = sys.stdout
    with open(copy, "w") as file:
        sys.stdout = Tee(screen, file)
        try:
            runpy.run_path(str(script), run_name="__main__")
        finally:
            sys.stdout = screen


if __name__ == "__main__":
    main()
