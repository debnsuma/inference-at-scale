"""Chapter 19, from one server to a fleet: figures, the animation, panels, outputs, numbers."""

from __future__ import annotations

import hashlib
from collections import Counter

from bookkit import charts
from bookkit.svg import Fig

CH = "19-one-server-to-a-fleet"
D = "code/19-one-server-to-a-fleet"
POLICY_KEYS = {"round robin": "rr", "least loaded": "ll", "prefix aware": "pa"}
DOOR_KEYS = {"open door": "open", "queue limit": "queue", "token allowance": "tokens"}
CASE_KEYS = ["warm", "local", "machine", "herd"]


def ms(v: float) -> str:
    return f"{v:,.0f}" if v >= 100 else f"{v:.1f}"


def pct(v: float) -> str:
    return f"{v * 100:.0f}"


# The fleet in one picture

def fleet_picture() -> Fig:
    """Tenants, one router, and replicas that each hold the whole model and a few prefixes."""
    f = Fig(720, 318, "Tenants send requests to a router, which picks one replica for each")
    f.tag(20, 8, "tenants")
    f.tag(270, 8, "router")
    f.tag(700, 8, "replicas: the same model on each GPU", "end")
    kept = [("A", "E", ""), ("B", "", ""), ("C", "F", "G"), ("D", "", "")]
    for i, name in enumerate("ABCD"):
        y = 52 + i * 62
        f.rect(20, y, 110, 34, "f-chip")
        f.text(75, y + 22, f"tenant {name}", "f-lbl small", "middle")
        f.wire([(130, y + 17), (270, 152 + (i - 1.5) * 12)])
    f.rect(270, 110, 130, 84, "f-box dark")
    f.text(335, 148, "router", "f-lbl head inv", "middle")
    f.text(335, 170, "picks a replica", "f-lbl small inv", "middle")
    for i, slots in enumerate(kept):
        y = 40 + i * 66
        hot = i == 2
        f.wire([(400, 152 + (i - 1.5) * 12), (498, y + 27)])
        f.rect(500, y, 200, 54, "f-box")
        f.text(512, y + 22, f"replica {i}", "f-lbl")
        f.text(512, y + 42, "one GPU", "f-lbl small mute")
        for s, tenant in enumerate(slots):
            x = 606 + s * 30
            cls = "f-chip ghost" if not tenant else "f-cell hot" if hot and tenant == "C" \
                else "f-cell cached"
            f.rect(x, y + 14, 26, 26, cls)
            if tenant:
                f.text(x + 13, y + 32, tenant, "f-lbl small", "middle")
    f.swatch(20, 306, "f-cell cached", "a prefix this replica has kept")
    f.swatch(270, 306, "f-cell hot", "tenant C's prefix: its requests are cheap here")
    return f


# One request, with and without the prefix (drawn to scale from 01_one_replica.py)

def request_bars(r: dict) -> Fig:
    miss, hit = r["miss"], r["hit"]
    top = charts.nice_max(miss["total_s"] * 1000)
    x0, w = 96, 580
    scale = w / top
    f = Fig(720, 236, "The time of one request when the prefix is missing and when it is kept")
    for i, (name, row) in enumerate((("miss", miss), ("hit", hit))):
        y = 44 + i * 70
        f.text(x0 - 12, y + 22, name, "f-lbl head", "end")
        read = (row["ttft_s"] - hit["ttft_s"]) * 1000  # reading the prefix
        own = hit["ttft_s"] * 1000  # the question and the first token
        rest = (row["total_s"] - row["ttft_s"]) * 1000  # the other tokens of the answer
        x = x0
        for width, cls in ((read, "f-bar"), (own, "f-cell cached"), (rest, "f-box")):
            if width > 0:
                f.rect(x, y, width * scale, 34, cls)
                x += width * scale
        fx = x0 + row["ttft_s"] * 1000 * scale
        f.line(fx, y - 8, fx, y + 42, "f-axis")
        f.text(fx + 6, y - 4, f"first token: {ms(row['ttft_s'] * 1000)} ms", "f-tick strong")
        f.text(x + 8, y + 22, f"{ms(row['total_s'] * 1000)} ms", "f-tick strong")
    axis = 178
    f.line(x0, axis, x0 + w, axis, "f-axis")
    for i in range(5):
        t = top * i / 4
        f.line(x0 + t * scale, axis - 4, x0 + t * scale, axis + 4, "f-axis")
        f.text(x0 + t * scale, axis + 18, f"{t:g}", "f-tick", "middle")
    f.text(x0 + w + 16, axis + 18, "ms", "f-tick")
    f.swatch(x0, 226, "f-bar", "reading the prefix")
    f.swatch(x0 + 170, 226, "f-cell cached", "the question, first token")
    f.swatch(x0 + 390, 226, "f-box", "the rest of the answer")
    return f


def cold_bars(r: dict) -> Fig:
    """The stages of a cold start, to scale, above the requests the same time would answer."""
    stages = [("read weights", r["read_s"]), ("copy to GPU", r["to_gpu_s"]),
              ("first request", r["first_s"])]
    total = sum(seconds for _, seconds in stages)
    x0, w = 30, 660
    scale = w / total
    f = Fig(720, 214, "The stages of a cold start, to scale")
    f.text(x0, 22, f"one cold start: {r['cold_s']:.1f} s", "f-lbl")
    x = x0
    for i, (name, seconds) in enumerate(stages):
        width = seconds * scale
        f.rect(x, 36, width, 38, "f-bar")
        # Labels sit under the bar on two rows, and the last one is right-aligned, so a
        # short stage can neither run into its neighbour's label nor leave the picture.
        row = 94 + (i % 2) * 18
        label = f"{name}: {seconds:.1f} s"
        if i == len(stages) - 1:
            f.line(x + width - 1, 74, x + width - 1, row - 12, "f-axis")
            f.text(x + width, row, label, "f-tick strong", "end")
        else:
            f.line(x + 1, 74, x + 1, row - 12, "f-axis")
            f.text(x + 2, row, label, "f-tick strong")
        x += width
    n = int(r["cold_s"] / r["hit"]["total_s"])
    cell = w / (r["cold_s"] / r["hit"]["total_s"])
    f.text(x0, 148, f"the same time spent answering: {n} requests", "f-lbl")
    for i in range(n):
        f.rect(x0 + i * cell, 160, cell, 24, "f-cell cached")
    f.text(x0, 204, "each square is one request whose prefix is already on the replica",
           "f-lbl small mute")
    return f


# The three policies, as the figure of a code panel

def policy_picture() -> Fig:
    busy = [2, 3, 0, 1]
    rows = [(1, "round robin", "the turn counter says 5, and 5 % 4 = 1", 1, None),
            (2, "least loaded", "the smallest number of unfinished requests", 2, None),
            (3, "prefix aware", "tenant 7's favourite, unless it has fallen behind", 3,
             ["2nd", "4th", "3rd", "1st"])]
    f = Fig(430, 398, "How each policy picks a replica for the same request")
    bw, x0 = 78, 50
    for n, title, sub, pick, order in rows:
        y = 12 + (n - 1) * 130
        with f.step(n):
            f.badge(22, y + 12, n)
            f.text(x0, y + 17, title, "f-lbl head")
            f.text(x0, y + 37, sub, "f-lbl small mute")
            for r in range(4):
                x = x0 + r * (bw + 10)
                f.rect(x, y + 48, bw, 40, "f-chip hot" if r == pick else "f-chip")
                f.text(x + bw / 2, y + 66, f"replica {r}", "f-lbl small", "middle")
                f.text(x + bw / 2, y + 82, f"busy: {busy[r]}", "f-lbl small", "middle")
                if order:
                    f.text(x + bw / 2, y + 104, order[r], "f-tick", "middle")
    return f


# The animation: ten requests of five tenants on four replicas, under two policies

SEQUENCE = "ABCDEABCDE"
HOME = {"A": 0, "B": 1, "C": 2, "D": 3, "E": 0}  # each tenant's favourite replica


def play(policy: str, upto: int):
    """Replicas with two prefix slots each, after the first `upto` requests."""
    slots = [[] for _ in range(4)]
    hits, last = 0, None
    for i, tenant in enumerate(SEQUENCE[:upto]):
        r = i % 4 if policy == "round robin" else HOME[tenant]
        hit = tenant in slots[r]
        if hit:
            slots[r].remove(tenant)
        elif len(slots[r]) == 2:
            slots[r].pop(0)
        slots[r].append(tenant)
        hits += hit
        last = (r, tenant, hit)
    return slots, hits, last


def routing_frame(upto: int) -> Fig:
    f = Fig(720, 372, "The same ten requests routed by round robin and by prefix affinity")
    f.text(20, 24, "requests, in order of arrival", "f-lbl small mute")
    for i, tenant in enumerate(SEQUENCE):
        x = 236 + i * 36
        cls = "f-chip hot" if i == upto - 1 else "f-chip" if i < upto else "f-chip ghost"
        f.rect(x, 6, 30, 28, cls)
        f.text(x + 15, 25, tenant, "f-lbl small" if i < upto else "f-lbl small mute", "middle")
    for lane, policy in enumerate(("round robin", "prefix aware")):
        y = 70 + lane * 150
        slots, hits, last = play(policy, upto)
        f.tag(20, y - 22, policy)
        for r in range(4):
            x = 20 + r * 176
            f.rect(x, y + 6, 152, 84, "f-box")
            f.text(x + 76, y + 26, f"replica {r}", "f-lbl small", "middle")
            for s in range(2):
                sx = x + 35 + s * 44
                tenant = slots[r][s] if s < len(slots[r]) else ""
                now = bool(last) and last[0] == r and last[1] == tenant
                cls = "f-chip ghost" if not tenant else \
                    ("f-cell cached" if last[2] else "f-cell hot") if now else "f-cell"
                f.rect(sx, y + 38, 38, 38, cls)
                if tenant:
                    f.text(sx + 19, y + 63, tenant, "f-lbl head", "middle")
        if last:
            note = "hit: only the question is read" if last[2] else "miss: the whole prefix is read"
            f.text(20, y + 112, f"request {upto}, tenant {last[1]}, goes to replica {last[0]}. "
                   + note, "f-lbl small")
        f.text(700, y - 8, f"prefix hits: {hits} of {upto}", "f-tick strong", "end")
    f.swatch(20, 360, "f-cell hot", "prefix being read now (a miss)")
    f.swatch(270, 360, "f-cell cached", "prefix reused now (a hit)")
    f.swatch(490, 360, "f-cell", "prefix kept from earlier")
    return f


def routing_frames() -> list[tuple[Fig, str]]:
    captions = {
        0: "Four replicas, each with room for two prefixes. Ten requests from tenants A to E "
           "are about to arrive.",
        1: "Request 1, from tenant A. No replica has its prefix, so both policies pay for a miss.",
        4: "After four requests the two fleets look the same: one prefix on each replica.",
        5: "Tenant E is new. Round robin puts it wherever the turn falls; prefix affinity sends "
           "it to its own favourite, replica 0.",
        6: "Tenant A returns. Round robin's turn falls on replica 1, which has never seen A. "
           "Prefix affinity returns A to replica 0: the first hit.",
        9: "Round robin sends D to replica 0, which is full, so tenant A's prefix is dropped "
           "to make room. Below, D finds its own prefix waiting on replica 3.",
        10: "The same ten requests: no hits above, five below. Nothing changed but where each "
            "request was sent.",
    }
    return [(routing_frame(n), text) for n, text in captions.items()]


# Charts

def hbars(label: str, rows: list[tuple[str, list[float]]], series: list[tuple[str, str]],
          unit: str, fmt="{:,.0f}", top: float | None = None, x0: float = 190) -> Fig:
    """Horizontal bars: one group per row, one bar per series. series: (legend, css class)."""
    top = top or charts.nice_max(max(max(v) for _, v in rows))
    w, bh = 570 - x0, 20
    group = len(series) * (bh + 6) + 22
    f = Fig(720, 30 + len(rows) * group + 34, label)
    for i, (name, values) in enumerate(rows):
        y = 26 + i * group
        f.text(x0 - 14, y + len(series) * (bh + 6) / 2 + 2, name, "f-lbl", "end")
        for j, (value, (_, cls)) in enumerate(zip(values, series, strict=True)):
            width = max(w * value / top, 2)
            f.rect(x0, y + j * (bh + 6), width, bh, cls)
            f.text(x0 + width + 8, y + j * (bh + 6) + 15, f"{fmt.format(value)} {unit}",
                   "f-tick strong")
    f.line(x0, 18, x0, 26 + len(rows) * group - 22, "f-axis")
    yl = 30 + len(rows) * group + 12
    for j, (legend, cls) in enumerate(series):
        f.swatch(190 + j * 270, yl, cls, legend)
    return f


def by_policy(r: dict, key: str, scale: float = 1.0) -> list[tuple[str, list[float]]]:
    loads = sorted({run["load"] for run in r["runs"]})
    return [(name, [next(run[key] * scale for run in r["runs"]
                         if run["policy"] == name and run["load"] == load) for load in loads])
            for name in POLICY_KEYS]


def load_series(r: dict) -> list[tuple[str, str]]:
    loads = sorted({run["load"] for run in r["runs"]})
    return [(f"light traffic ({pct(loads[0])}% of capacity)", "f-bar ink"),
            (f"heavy traffic ({pct(loads[-1])}%)", "f-bar")]


def bucket_picture() -> Fig:
    """A token bucket: a steady drip in, a request's cost out, a lid on top."""
    f = Fig(720, 232, "A token bucket fills at a steady rate and each request takes its cost out")
    f.rect(290, 60, 140, 130, "f-box")
    f.rect(290, 110, 140, 80, "f-cell cached")
    f.line(290, 60, 430, 60, "f-axis")
    f.text(360, 156, "level", "f-lbl head", "middle")
    f.text(442, 66, "burst: the most it can hold", "f-lbl small")
    f.wire([(360, 12), (360, 58)])
    f.text(372, 30, "rate: tokens added every second", "f-lbl small")
    f.rect(40, 122, 150, 40, "f-chip hot")
    f.text(115, 147, "request: cost", "f-lbl", "middle")
    f.wire([(288, 142), (192, 142)])
    f.text(40, 186, "level >= cost: take it, let the", "f-lbl small mute")
    f.text(40, 204, "request in", "f-lbl small mute")
    f.text(442, 132, "level < cost: refuse at once,", "f-lbl small mute")
    f.text(442, 150, "before any GPU is touched", "f-lbl small mute")
    f.text(290, 216, "one bucket for each tenant", "f-lbl small")
    return f


def busy_chart(busy: list) -> Fig:
    """p99 wait against busy share. The series are named beside their last points, clear of
    the grid lines, which the kit's own end labels would cross here."""
    n1, n8 = [row["p99_wait_n1"] for row in busy], [row["p99_wait_n8"] for row in busy]
    f = charts.line_chart(
        "Simulated 99th percentile wait as replicas are kept busier",
        [f"{pct(row['busy'])}%" for row in busy], [("1 replica", n1, "a"), ("8 replicas", n8, "b")],
        "p99 wait, in request lengths (simulated)", "share of time a replica is busy",
        end_labels=False)
    top = charts.nice_max(max(n1))
    for name, values, dy in (("1 replica", n1, 4), ("8 replicas", n8, -12)):
        y = 264 - 230 * values[-1] / top
        f.text(546 - 14, y + dy, f"{name}: {values[-1]:.1f}", "f-tick strong", "end")
    return f


def settings_run(r: dict, policy: str, load: float, slots: int, spill: int) -> dict:
    """One replay of 02b_routing_settings.py. Round robin has no spill allowance."""
    want = spill if policy == "prefix aware" else None
    return next(run for run in r["runs"] if run["policy"] == policy and run["load"] == load
                and run["slots"] == slots and run["spill"] == want)


def load_chart(r: dict) -> Fig:
    """Share answered within a second against load, for the two policies. Each series is named
    at the load where the two are furthest apart, clear of both lines and of the grid."""
    loads = sorted({run["load"] for run in r["runs"]})
    rr = [100 * settings_run(r, "round robin", load, r["slots"], r["spill"])["good_share"]
          for load in loads]
    pa = [100 * settings_run(r, "prefix aware", load, r["slots"], r["spill"])["good_share"]
          for load in loads]
    f = charts.line_chart(
        "Share of requests answered within a second, as the load grows",
        [f"{pct(load)}%" for load in loads], [("round robin", rr, "b"), ("prefix aware", pa, "a")],
        "answered within 1 s, %", "load, as a share of what the fleet could do on hits alone",
        end_labels=False)
    k = max(range(len(loads)), key=lambda i: pa[i] - rr[i])
    x = 96 + k * 450 / (len(loads) - 1)
    f.text(x + 12, 264 - 218 * pa[k] / 100 + 4, f"prefix aware: {pa[k]:.0f} %", "f-tick strong")
    f.text(x - 12, 264 - 218 * rr[k] / 100 + 18, f"round robin: {rr[k]:.0f} %", "f-tick strong",
           "end")
    return f


def figures(result) -> dict:
    one = result("a100", CH, "01_one_replica")
    routing = result("a100", CH, "02_routing")
    settings = result("a100", CH, "02b_routing_settings")
    door = result("a100", CH, "03_admission")
    scale = result("a100", CH, "04_scale_out")["rows"]
    surge = result("a100", CH, "05_autoscale")
    cost = result("a100", CH, "06_capacity_cost")
    busy = cost["busy"]
    return {
        "c19_fleet": fleet_picture(),
        "c19_request": request_bars(one),
        "c19_cold": cold_bars(one),
        "c19_policy": policy_picture(),
        "c19_hits": hbars("Share of requests that found their prefix, by routing policy",
                          by_policy(routing, "hit_rate", 100), load_series(routing), "%",
                          top=100),
        "c19_p99": hbars("99th percentile time to first token, by routing policy",
                         by_policy(routing, "ttft_p99_ms"), load_series(routing), "ms"),
        "c19_load": load_chart(settings),
        "c19_bucket": bucket_picture(),
        "c19_door": hbars(
            "What each way of guarding the door did to ordinary tenants and to the noisy one",
            [(run["door"], [run["ordinary"]["good_share"] * 100, run["noisy_refused"] * 100])
             for run in door["runs"]],
            [("ordinary requests answered in time", "f-bar"),
             ("noisy tenant's requests refused", "f-bar ink")], "%", top=100),
        "c19_scale": charts.bar_chart(
            "Goodput as replicas are added", [str(row["replicas"]) for row in scale],
            [row["goodput"] for row in scale], "requests a second answered in time",
            "replicas", fmt="{:.1f}"),
        "c19_surge": hbars(
            "Simulated share of late requests after a surge, by how fast a replica starts",
            [(row["case"], [row["late_share"] * 100]) for row in surge["rows"]],
            [("requests later than the target (simulated)", "f-bar")], "%", top=100, x0=280),
        "c19_busy": busy_chart(busy),
        "c19_cost": charts.bar_chart(
            "Dollars per million generated tokens, by batch size",
            [str(b["batch"]) for b in cost["batches"]],
            [b["dollars_per_million"] for b in cost["batches"]],
            "$ per million tokens", "sequences decoded together on one GPU", fmt="${:.2f}"),
    }


def animations(result) -> dict:
    return {"c19_routing": routing_frames()}


PANELS = {
    "c19_policy": ("c19_policy", f"{D}/fleet.py", ("turn = itertools.count()", "            return r"),
                   {1: ["each replica in turn", "next(turn)"],
                    2: ["fewest unfinished", "a tie is broken", "order = ", "random.shuffle",
                        "return min("],
                    3: ["this tenant's favourite", "for r in favourites",
                        "unless it has fallen", "busy[r] <= min(busy)", "return r"]}, "even"),
}

LISTINGS = {
    "c19_serve": (f"{D}/replica.py", "Replica.serve"),
    "c19_replay": (f"{D}/fleet.py", "replay"),
    "c19_favourites": (f"{D}/fleet.py", "favourites"),
    "c19_bucket": (f"{D}/fleet.py", "TokenBucket"),
    "c19_simulate": (f"{D}/simulate.py", "simulate"),
    "c19_scaler": (f"{D}/05_autoscale.py", ("def make_scaler():", "    return scaler")),
}

OUTPUTS = {
    "c19_one": ("a100", CH, "01_one_replica"),
    "c19_routing": ("a100", CH, "02_routing"),
    "c19_routing_spark": ("spark", CH, "02_routing"),
    "c19_settings": ("a100", CH, "02b_routing_settings"),
    "c19_door": ("a100", CH, "03_admission"),
    "c19_scale": ("a100", CH, "04_scale_out"),
    "c19_surge": ("a100", CH, "05_autoscale"),
    "c19_cost": ("a100", CH, "06_capacity_cost"),
}


def variables(result) -> dict:
    v: dict = {}
    for m in ("a100", "spark"):
        one = result(m, CH, "01_one_replica")
        surge = result(m, CH, "05_autoscale")
        cost = result(m, CH, "06_capacity_cost")
        miss, hit = one["miss"], one["hit"]
        v[m] = {
            "one": {
                "weights_gb": f"{one['weights_bytes'] / 2**30:.1f}",
                "read": f"{one['read_s']:.1f}", "to_gpu": f"{one['to_gpu_s']:.1f}",
                "first": f"{one['first_s']:.1f}", "cold": f"{one['cold_s']:.1f}",
                "miss_ttft": ms(miss["ttft_s"] * 1000), "miss_total": ms(miss["total_s"] * 1000),
                "hit_ttft": ms(hit["ttft_s"] * 1000), "hit_total": ms(hit["total_s"] * 1000),
                "ttft_ratio": f"{miss['ttft_s'] / hit['ttft_s']:.0f}",
                "total_ratio": f"{miss['total_s'] / hit['total_s']:.1f}",
                "miss_rps": f"{1 / miss['total_s']:.1f}", "hit_rps": f"{1 / hit['total_s']:.1f}",
                "cold_requests": int(one['cold_s'] / hit['total_s']),
                "prefix": f"{one['prefix']:,}", "question": one["question"],
                "answer": one["answer"],
            },
            "surge": {
                "service": ms(surge["service_s"] * 1000), "cold": f"{surge['cold_s']:.1f}",
                "calm": f"{surge['calm_rate']:.1f}", "peak": f"{4 * surge['calm_rate']:.1f}",
                "requests": f"{surge['requests']:,}", "new_machine": surge["new_machine_s"],
                "timeout": surge["timeout_s"], "surge_at": surge["surge_at"],
                **{key: {"late": pct(row["late_share"]), "worst": f"{row['worst_wait_s']:.1f}",
                         "bad": f"{row['bad_seconds']:.0f}", "replicas": row["replicas_at_end"],
                         "wasted": f"{row['wasted']:,}", "attempts": f"{row['attempts']:,}",
                         "cold": f"{row['cold_s']:.0f}"}
                   for key, row in zip(CASE_KEYS, surge["rows"], strict=True)},
            },
            "cost": {
                "price": f"{cost['dollars_per_gpu_hour']:.2f}",
                **{f"b{b['batch']}": {"tps": f"{b['tokens_per_s']:,.0f}",
                                      "dollars": f"{b['dollars_per_million']:.2f}"}
                   for b in cost["batches"]},
                "batch_gain": f"{cost['batches'][-1]['tokens_per_s'] / cost['batches'][0]['tokens_per_s']:.0f}",
                **{f"u{pct(row['busy'])}": {"factor": f"{row['cost_factor']:.2f}",
                                            "n1": f"{row['p99_wait_n1']:.1f}",
                                            "n8": f"{row['p99_wait_n8']:.1f}"}
                   for row in cost["busy"]},
                "plan_peak": cost["plan"]["peak"], "plan_service": cost["plan"]["service_s"],
                "plan_replicas": cost["plan"]["replicas"],
                "plan_day": f"{cost['plan']['dollars_per_day']:,.0f}",
            },
        }
    routing = result("a100", CH, "02_routing")
    door = result("a100", CH, "03_admission")
    scale = result("a100", CH, "04_scale_out")
    info = routing["replica_info"]
    loads = sorted({run["load"] for run in routing["runs"]})
    v["a100"]["route"] = {
        "replicas": routing["replicas"], "tenants": routing["tenants"],
        "seconds": routing["seconds"], "slo_ms": f"{routing['slo_s'] * 1000:.0f}",
        "ready_slowest": f"{max(i['ready_s'] for i in info):.1f}",
        "ready_fastest": f"{min(i['ready_s'] for i in info):.1f}",
        "read_slowest": f"{max(i['read_s'] for i in info):.1f}",
    }
    for tag, load in zip(("light", "heavy"), (loads[0], loads[-1]), strict=True):
        runs = {run["policy"]: run for run in routing["runs"] if run["load"] == load}
        first = next(iter(runs.values()))
        v["a100"]["route"][tag] = {
            "load": pct(load), "rate": f"{first['rate']:.1f}", "requests": first["requests"],
            **{POLICY_KEYS[name]: {
                "hits": pct(run["hit_rate"]), "p50": ms(run["ttft_p50_ms"]),
                "p99": ms(run["ttft_p99_ms"]), "goodput": f"{run['goodput']:.1f}",
                "good": pct(run["good_share"])} for name, run in runs.items()},
        }
    st = result("a100", CH, "02b_routing_settings")

    def pair(load, slots, spill):
        out = {"rate": f"{settings_run(st, 'round robin', load, slots, spill)['requests'] / st['seconds']:.1f}"}
        for name, key in (("round robin", "rr"), ("prefix aware", "pa")):
            run = settings_run(st, name, load, slots, spill)
            out[key] = {"hits": pct(run["hit_rate"]), "p50": ms(run["ttft_p50_ms"]),
                        "p99": ms(run["ttft_p99_ms"]), "good": pct(run["good_share"]),
                        "half": pct(run["good_share_half_s"])}
        return out

    def favourite(tenant, n):  # the same scramble as favourites() in fleet.py
        return max(range(n), key=lambda r: hashlib.sha1(f"{tenant}/{r}".encode()).hexdigest())

    crowd = Counter(favourite(t, st["replicas"]) for t in range(st["tenants"]))
    loads = sorted({run["load"] for run in st["runs"]})
    v["a100"]["set"] = {
        "most_favoured": max(crowd.values()),
        "full": pct(st["full_if_all_miss"]), "seconds": st["seconds"], "slots": st["slots"],
        "spill": st["spill"], "replays": len(st["runs"]),
        "lowest": pct(loads[0]), "highest": pct(loads[-1]),
        **{f"l{pct(load)}": pair(load, st["slots"], st["spill"]) for load in loads},
        **{f"s{slots}p{spill}": {f"l{pct(load)}": pair(load, slots, spill)
                                 for load in (loads[0], loads[3])}
           for slots, spill in ((3, 1), (6, 2), (3, 2))},
    }
    v["a100"]["door"] = {
        "quiet": door["quiet_requests"], "noisy": door["noisy_requests"],
        "seconds": door["seconds"], "limit": door["queue_limit"], "share": pct(door["share"]),
        "cost": f"{door['cost_tokens']:,}",
        **{DOOR_KEYS[run["door"]]: {
            "p99": ms(run["ordinary"]["ttft_p99_ms"]), "good": pct(run["ordinary"]["good_share"]),
            "hits": pct(run["ordinary"]["hit_rate"]), "refused": run["ordinary"]["rejected"],
            "noisy_refused": pct(run["noisy_refused"])} for run in door["runs"]},
    }
    rows = scale["rows"]
    v["a100"]["scale"] = {
        "load": pct(scale["load"]),
        **{f"n{row['replicas']}": {"rate": f"{row['rate']:.1f}", "goodput": f"{row['goodput']:.1f}",
                                   "p99": ms(row["ttft_p99_ms"]), "hits": pct(row["hit_rate"])}
           for row in rows},
        "gain": f"{rows[-1]['goodput'] / rows[0]['goodput']:.1f}",
        "replica_gain": f"{rows[-1]['replicas'] / rows[0]['replicas']:.0f}",
        "first": rows[0]["replicas"], "last": rows[-1]["replicas"],
    }
    mem = result("spark", "02-kv-cache", "04_cache_memory")
    one, surge = result("a100", CH, "01_one_replica"), result("a100", CH, "05_autoscale")
    v["prefix_gb"] = f"{mem['bytes_per_token'] * one['prefix'] / 2**30:.1f}"
    v["busy_target"] = pct(surge["busy_target"])
    v["most"] = surge["most"]
    return {"c19": v}
