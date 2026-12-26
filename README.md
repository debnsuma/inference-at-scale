# Inference at Scale

**Read the book: <https://debnsuma.github.io/inference-at-scale/>** ([PDF](https://debnsuma.github.io/inference-at-scale/Inference-at-Scale.pdf))

LLM inference at scale, from first principles. Every idea is explained with a diagram, the
maths behind it, and a short script that measures it on a real GPU. The book starts from a
single request on one GPU and works up to serving many users across many machines.

This repository holds the book. The code it explains has a repository of its own:
**[inference-at-scale-code](https://github.com/debnsuma/inference-at-scale-code)**. Read the two side by side: each
chapter of the book has a folder of the same name in the code repository.

The book is a work in progress.

## How the book is built

The pages are built from the code and from the results the code measured, so the two cannot
drift apart. Code listings are read from the scripts with their real line numbers, and every
number, table and chart is read from the result files in the code repository. Where a diagram
sits beside a listing, selecting a block highlights the lines that implement it.

To build it yourself, check out both repositories side by side:

```bash
git clone https://github.com/debnsuma/inference-at-scale.git
git clone https://github.com/debnsuma/inference-at-scale-code.git
cd inference-at-scale
make book      # needs uv, Quarto, and Chrome or Chromium for the PDF
```

It writes the site and a PDF of the whole book to `book/_book/`. Open `book/_book/index.html`
in a browser to read it. A push to `main` rebuilds and publishes the book.

## Companion

[Distributed Training at Scale](https://debnsuma.github.io/distributed-training-at-scale/) covers how the model is trained in the first place.
