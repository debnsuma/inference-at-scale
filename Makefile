# Every target runs through uv. `make setup` is the only step a fresh clone needs.
.PHONY: setup check test lint run

setup:
	uv sync

check:
	uv run python -m ias

test:
	uv run pytest -q

lint:
	uv run ruff check .

# Runs every chapter. To run one, use:  bash code/<chapter>/run.sh
run: check
	@for script in code/*/run.sh; do bash $$script || exit 1; done

.PHONY: book
# The book tools need two small packages and no GPU, so they run without the project install.
KIT := uv run --no-project --with pygments --with pyyaml --with pypdf python -m

book:
	$(KIT) bookkit.build
	cd book && quarto render
	$(KIT) bookkit.site book/_book
	$(KIT) bookkit.pdf book
