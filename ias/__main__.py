"""`uv run python -m ias` prints what this machine is, before any script runs."""

from ias import DEFAULT_MODEL, environment, machine_tag

for key, value in environment().items():
    print(f"{key:<14}{value}")
print(f"{'results tag':<14}{machine_tag()}")
print(f"{'model':<14}{DEFAULT_MODEL}")
