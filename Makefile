# Builds the book. The code and the measured results it is built from live in the code
# repository, checked out beside this one as inference-at-scale-code (or set CODE_DIR).
.PHONY: book lint

KIT := uv run --no-project --with pygments --with pyyaml --with pypdf python -m

book:
	$(KIT) bookkit.build
	cd book && quarto render
	$(KIT) bookkit.site book/_book
	$(KIT) bookkit.pdf book

lint:
	uv run --no-project --with ruff ruff check .
