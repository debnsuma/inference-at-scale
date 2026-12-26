# Every target runs through uv. `make setup` is the only step a fresh clone needs.
CH1 := code/01-introduction
CH2 := code/02-kv-cache

.PHONY: setup check test lint ch1 ch2 run

setup:
	uv sync

check:
	uv run python -m ias

test:
	uv run pytest -q

lint:
	uv run ruff check .

ch1:
	uv run python -m ias.run $(CH1)/01_first_generation.py
	uv run python -m ias.run $(CH1)/02_prefill_vs_decode.py

ch2:
	uv run python -m ias.run $(CH2)/01_naive_loop.py
	uv run python -m ias.run $(CH2)/02_cache_equivalence.py
	uv run python -m ias.run $(CH2)/03_latency_benchmark.py
	uv run python -m ias.run $(CH2)/04_cache_memory.py
	uv run python -m ias.run $(CH2)/05_serving_capacity.py

run: check ch1 ch2

.PHONY: book
# The book tools need two small packages and no GPU, so they run without the project install.
KIT := uv run --no-project --with pygments --with pyyaml --with pypdf python -m

book:
	$(KIT) bookkit.build
	cd book && quarto render
	$(KIT) bookkit.site book/_book
	$(KIT) bookkit.pdf book
