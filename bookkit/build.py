"""Turn the code and the measured results into everything the book includes.

    uv run python -m bookkit.build

Writes book/_generated/ (figures, panels, listings, page head), book/_variables.yml (every
number the text quotes) and figures/*.svg. Fails if the book refers to code or results that
are missing, so the pages cannot drift away from the scripts.
"""

from __future__ import annotations

import importlib
import json
import pkgutil
from pathlib import Path

import yaml

from bookkit import charts, figures, results_root
from bookkit.anim import player
from bookkit.listing import listing, panel, terminal
from bookkit.svg import Fig
from bookkit.theme import page_head

ROOT = Path(__file__).resolve().parent.parent
BOOK, GEN, SVG = ROOT / "book", ROOT / "book" / "_generated", ROOT / "figures"
MACHINES = {"spark": ("nvidia-gb10", "DGX Spark"), "a100": ("nvidia-a100-sxm4-80gb", "A100 server")}
PRIMARY = "spark"  # the machine whose runs the charts show


def result(machine: str, chapter: str, name: str) -> dict:
    path = results_root() / MACHINES[machine][0] / chapter / f"{name}.json"
    if not path.exists():
        raise SystemExit(f"missing result {path}: run `make run` on that machine")
    return json.loads(path.read_text())


def ms(v: float) -> str:
    return f"{v:.0f}" if v >= 100 else f"{v:.1f}"


def agreement(kv: dict) -> str:
    """At how many context lengths the cached and uncached loops chose the same tokens."""
    words = ["none", "one", "two", "three", "four", "five", "six", "seven", "eight"]
    same = sum(r["same_tokens"] == kv["steps"] for r in kv["rows"])
    n = len(kv["rows"])
    return f"all {words[n]} context lengths" if same == n else f"{words[same]} of the {words[n]} context lengths"


def variables() -> dict:
    v: dict = {"model": result(PRIMARY, "02-kv-cache", "04_cache_memory")["model"]}
    for m, (_, pretty) in MACHINES.items():
        first = result(m, "01-introduction", "01_first_generation")
        pf = result(m, "01-introduction", "02_prefill_vs_decode")
        kv = result(m, "02-kv-cache", "03_latency_benchmark")
        cap = result(m, "02-kv-cache", "05_serving_capacity")
        env = json.loads((results_root() / MACHINES[m][0] / "machine.json").read_text())
        v[m] = {
            "name": pretty, "gpu": env["gpu"], "memory_gb": f"{env['memory_gb']:.0f}",
            "torch": env["torch"].split("+")[0],
            "ch1": {"ttft": ms(first["ttft_ms"]), "tpot": ms(first["tpot_ms"]),
                    "tps": f"{1000 / first['tpot_ms']:.0f}", "prompt_tokens": first["prompt_tokens"],
                    "output_tokens": first["output_tokens"], "total": ms(sum(first["token_ms"])),
                    "long_s": f"{(first['ttft_ms'] + 499 * first['tpot_ms']) / 1000:.0f}",
                    "weights_gb": f"{cap['weights_bytes'] / 2**30:.1f}"},
            "pf": {f"p{r['prompt_tokens']}": {
                "ms": ms(r["prefill_ms"]), "decode_ms": ms(r["decode_ms"]),
                "rate": f"{r['prompt_tokens'] / r['prefill_ms'] * 1000:,.0f}",
                "decode_rate": f"{1000 / r['decode_ms']:.0f}"} for r in pf["rows"]},
            "kv": {"agree": agreement(kv),
                   **{f"c{r['context']}": {"no": ms(r["no_cache_mean_ms"]), "cache": ms(r["cache_mean_ms"]),
                                           "speedup": f"{r['speedup']:.1f}"} for r in kv["rows"]}},
            "cap": {"weights_gb": f"{cap['weights_bytes'] / 2**30:.1f}",
                    "budget_gb": f"{(cap['total_bytes'] * (1 - cap['reserve']) - cap['weights_bytes']) / 2**30:.0f}",
                    **{f"u{r['context']}": r["users"] for r in cap["rows"]},
                    **{f"mb{r['context']}": f"{r['bytes_per_user'] / 2**20:,.0f}" for r in cap["rows"]}},
        }
    v["kvsame"] = {"steps": result(PRIMARY, "02-kv-cache", "03_latency_benchmark")["steps"]}
    naive = result(PRIMARY, "02-kv-cache", "01_naive_loop")
    eq = result(PRIMARY, "02-kv-cache", "02_cache_equivalence")
    mem = result(PRIMARY, "02-kv-cache", "04_cache_memory")
    v["tiny"] = {"prompt_len": naive["prompt_len"], "steps": len(naive["steps"]),
                 "naive_total": naive["total"], "naive_needed": naive["needed"],
                 "naive_ratio": f"{naive['total'] / naive['needed']:.1f}",
                 "eq_naive": f"{eq['positions_naive']:,}", "eq_cached": eq["positions_cached"],
                 "eq_ratio": f"{eq['positions_naive'] / eq['positions_cached']:.0f}",
                 "eq_gap": f"{eq['max_logit_gap']:.0e}"}
    v["mem"] = {"layers": mem["layers"], "kv_heads": mem["kv_heads"], "head_dim": mem["head_dim"],
                "per_token_kb": f"{mem['bytes_per_token'] / 1024:.0f}",
                **{f"s{r['tokens']}": f"{r['measured_bytes'] / 2**20:,.0f}" for r in mem["rows"]},
                "models": {m["model"].lower().replace(" ", "_").replace(".", "_").replace("-", "_"): {
                    "kb": f"{m['bytes_per_token'] / 1024:.0f}",
                    "full_gb": f"{m['bytes_full_context'] / 2**30:.1f}",
                    "context": f"{m['context']:,}"} for m in mem["models"]}}
    return v


def build_figures() -> dict[str, Fig]:
    first = result(PRIMARY, "01-introduction", "01_first_generation")
    pf = result(PRIMARY, "01-introduction", "02_prefill_vs_decode")["rows"]
    kv = result(PRIMARY, "02-kv-cache", "03_latency_benchmark")["rows"]
    mem = result(PRIMARY, "02-kv-cache", "04_cache_memory")
    cap = result(PRIMARY, "02-kv-cache", "05_serving_capacity")["rows"]
    return {
        "cover": figures.cover(),
        "shape_demo": figures.shape_demo(),
        "token_stream": figures.token_stream(first),
        "pressures": figures.pressures(),
        "timeline": figures.timeline(first),
        "prefill_vs_decode": charts.line_chart(
            "Prefill time and decode step time as the prompt grows",
            [str(r["prompt_tokens"]) for r in pf],
            [("prefill", [r["prefill_ms"] for r in pf], "a"),
             ("one decode step", [r["decode_ms"] for r in pf], "b")],
            "milliseconds", "tokens in the prompt"),
        "naive_triangle": figures.naive_triangle(result(PRIMARY, "02-kv-cache", "01_naive_loop")),
        "attention_full": figures.attention(cached=False),
        "cache_growth": figures.cache_growth(mem["bytes_per_token"]),
        "formula": figures.formula(mem),
        "kv_latency": charts.line_chart(
            "Time per generated token, with and without the KV cache",
            [str(r["context"]) for r in kv],
            [("no cache", [r["no_cache_mean_ms"] for r in kv], "a"),
             ("with cache", [r["cache_mean_ms"] for r in kv], "b")],
            "ms per generated token", "tokens already in the context"),
        "model_bytes": figures.bars(
            "KV cache bytes per token for several models",
            [m["model"] for m in mem["models"]],
            [m["bytes_per_token"] / 1024 for m in mem["models"]],
            "KB of cache per token", "model"),
        "users": figures.bars(
            "Concurrent users that fit, by context length",
            [f"{r['context']:,}" for r in cap], [r["users"] for r in cap],
            "users that fit", "tokens of context per user"),
    }


FLOWS = {
    "journey": figures.flow("One request from prompt to answer", [
        ("Tokenize the prompt", "text becomes token ids"),
        ("Prefill", "the whole prompt in one pass"),
        ("Pick the next token", "the likeliest, from the last row"),
        ("Show it to the user", "token id becomes text"),
        ("Decode", "one new token in, the rest is reused")], loop=(3, 5)),
    "naive_loop": figures.flow("Generation without a cache", [
        ("Feed the whole sequence", "all S tokens, every step"),
        ("Keep the last row", "the other S - 1 rows are dropped"),
        ("Append the new token", "the sequence is one longer")], loop=(1, 3)),
    "cached_loop": figures.flow("Generation with a KV cache", [
        ("Prefill", "the prompt, once, keeping K and V"),
        ("Pick the next token", "from the last row"),
        ("Append it to the text", ""),
        ("Decode", "only the new token, plus the cache")], loop=(2, 4)),
}

PANELS = {
    "journey": ("journey", "code/01-introduction/01_first_generation.py",
                ("chat = [", "out = model(next_id"),
                {1: ["chat = [", "apply_chat_template", "enable_thinking", "ids = tok("],
                 2: ["# Prefill", "model(ids, use_cache=True)"],
                 3: ["argmax"], 4: ["tok.decode", "print(piece", "pieces.append"],
                 5: ["# Decode", "model(next_id"]}, "code-wide"),
    "naive_loop": ("naive_loop", "code/02-kv-cache/tiny_gpt.py", "generate_naive",
                   {1: ["model(ids)"], 2: ["logits[:, -1]", "logits_per_step.append"],
                    3: ["torch.cat"]}, "code-wide"),
    "decode_step": ("attention_cached", "code/02-kv-cache/tiny_gpt.py", "Attention.forward",
                    {1: ["self.W_q", "self.W_k", "self.W_v"],
                     2: ["cache is not None", "torch.cat"],
                     3: ["T, S =", "scores", "future", "# The T queries"],
                     4: ["out = weights", "B = x.shape", "out.transpose", "return self.W_o"]}, "even"),
    "cached_loop": ("cached_loop", "code/02-kv-cache/tiny_gpt.py", "generate_cached",
                    {1: ["# prefill"], 2: ["last = logits", "logits_per_step.append", "argmax"],
                     3: ["torch.cat"], 4: ["model(nxt, cache)"]}, "code-wide"),
}

OUTPUTS = {
    "first_generation": (PRIMARY, "01-introduction", "01_first_generation"),
    "prefill_decode": (PRIMARY, "01-introduction", "02_prefill_vs_decode"),
    "naive_loop": (PRIMARY, "02-kv-cache", "01_naive_loop"),
    "equivalence": (PRIMARY, "02-kv-cache", "02_cache_equivalence"),
    "latency": (PRIMARY, "02-kv-cache", "03_latency_benchmark"),
    "memory": (PRIMARY, "02-kv-cache", "04_cache_memory", ("model:", "Every new token adds")),
    "capacity": (PRIMARY, "02-kv-cache", "05_serving_capacity"),
}

LISTINGS = {
    "formula_bytes": ("code/02-kv-cache/tiny_gpt.py", "formula_bytes"),
    "measure_cache": ("code/02-kv-cache/04_cache_memory.py", ("for S in [", "assert measured")),
    "timer": ("code/01-introduction/02_prefill_vs_decode.py", ("def now():", "return time.perf_counter()")),
}


def output(machine: str, chapter: str, script: str, clip=None, command: str = "") -> str:
    """The saved output of one script on one machine, as a terminal card."""
    path = results_root() / MACHINES[machine][0] / chapter / f"{script}.txt"
    if not path.exists():
        raise SystemExit(f"missing output {path}: run `make run` on that machine")
    command = command or f"uv run python code/{chapter}/{script}.py"
    return terminal(command, path.read_text(), f"on the {MACHINES[machine][1]}", clip)


def chapter_modules() -> list:
    """Each later chapter keeps its figures, panels and numbers in bookkit/chapters/chNN.py."""
    import bookkit.chapters as package
    names = sorted(m.name for m in pkgutil.iter_modules(package.__path__))
    return [importlib.import_module(f"bookkit.chapters.{name}") for name in names]


def raw(html: str) -> str:
    return "```{=html}\n" + html + "\n```\n"


def main() -> None:
    figs = build_figures() | FLOWS | {"attention_cached": figures.attention(cached=True)}
    panels, listings, outputs, numbers = dict(PANELS), dict(LISTINGS), dict(OUTPUTS), variables()
    animations: dict = {}
    for module in chapter_modules():
        for target, extra in ((figs, module.figures(result)), (panels, getattr(module, "PANELS", {})),
                              (listings, getattr(module, "LISTINGS", {})),
                              (outputs, getattr(module, "OUTPUTS", {})),
                              (animations, getattr(module, "animations", lambda r: {})(result)),
                              (numbers, getattr(module, "variables", lambda r: {})(result))):
            clash = set(target) & set(extra)
            if clash:
                raise SystemExit(f"{module.__name__} reuses the names {sorted(clash)}")
            target.update(extra)
    # Everything is made in memory first, so a failure leaves the last good build in place.
    files: dict[Path, str] = {}
    for name, fig in figs.items():
        files[SVG / f"{name}.svg"] = fig.standalone()
        files[GEN / f"fig_{name}.html"] = raw(f'<div class="ias-figure">{fig.inline()}</div>')
    for name, frames in animations.items():
        files[GEN / f"anim_{name}.html"] = raw(player(frames))
    for name, (fig, path, scope, steps, layout) in panels.items():
        files[GEN / f"panel_{name}.html"] = raw(panel(figs[fig].inline(), path, scope, steps, layout))
    for name, spec in outputs.items():
        files[GEN / f"out_{name}.html"] = raw(output(*spec))
    for name, (path, scope) in listings.items():
        files[GEN / f"code_{name}.html"] = raw(listing(path, scope))
    files[GEN / "head.html"] = page_head()
    files[BOOK / "_variables.yml"] = ("# Generated by bookkit.build from results/. Do not edit.\n"
                                      + yaml.safe_dump(numbers, sort_keys=False))
    GEN.mkdir(parents=True, exist_ok=True)
    SVG.mkdir(exist_ok=True)
    for old in list(GEN.glob("*")) + list(SVG.glob("*.svg")):
        if old not in files:
            old.unlink()
    for path, text in files.items():
        path.write_text(text)
    print(f"built {len(figs)} figures, {len(animations)} animations, {len(panels)} code panels, "
          f"{len(listings)} listings, {len(outputs)} outputs")


if __name__ == "__main__":
    main()
