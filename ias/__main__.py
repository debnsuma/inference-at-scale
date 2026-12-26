"""`uv run python -m ias` prints what this machine is, before any script runs."""

import sys

from ias import DEFAULT_MODEL, environment, machine_tag

if "--tag" in sys.argv:  # used by the run scripts to name this machine's results folder
    print(machine_tag())
    raise SystemExit

for key, value in environment().items():
    print(f"{key:<14}{value}")
print(f"{'results tag':<14}{machine_tag()}")
print(f"{'model':<14}{DEFAULT_MODEL}")
