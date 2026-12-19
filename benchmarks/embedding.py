"""Recompute the paired embedding study with only the Python standard library."""
import json
import math
from pathlib import Path
from statistics import mean

DATA = Path(__file__).with_suffix(".json")


def positive(value):
    if type(value) not in (float, int) or not math.isfinite(value) or value <= 0:
        raise ValueError("Expected a positive, finite observation")
    return value


def summarize(data):
    modes = ["compiled", "original", "original", "compiled"]
    if [run["mode"] for run in data["runs"]] != modes:
        raise ValueError("Expected four runs in the recorded crossover order")
    if len(data["quiz"]) != 12:
        raise ValueError("Expected twelve quiz items")
    for item in data["quiz"]:
        for key in ("gold", "original", "compiled"):
            if item[key] not in ("A", "B", "C", "D"):
                raise ValueError("Unknown choice")
    result = {}
    for mode in ("original", "compiled"):
        gaps, first = [], []
        for run in data["runs"]:
            if run["mode"] != mode:
                continue
            if len(run["requests"]) != 3:
                raise ValueError("Incomplete run")
            for request in run["requests"]:
                if len(request["gaps_ms"]) != 32:
                    raise ValueError("Incomplete request")
                first.append(positive(request["ttft_ms"]))
                gaps.extend(map(positive, request["gaps_ms"]))
        result[mode] = dict(
            gib=positive(data["bytes"][mode]) / 2**30,
            tps=1000 / mean(gaps),
            n=len(gaps),
            ttft=mean(first) / 1000,
            p95=sorted(gaps)[math.ceil(.95 * len(gaps)) - 1],
            correct=sum(q[mode] == q["gold"] for q in data["quiz"]),
        )
    return result


if __name__ == "__main__":
    rows = summarize(json.loads(DATA.read_text(encoding="utf-8")))
    print("mode        GiB    tok/s    TTFT(s)  P95(ms)   quiz    intervals")
    for name, row in rows.items():
        print(f"{name:10} {row['gib']:6.2f} {row['tps']:8.4f} {row['ttft']:8.3f}"
              f" {row['p95']:8.2f} {row['correct']:5}/12 {row['n']:8}")
    for key in ("gib", "tps"):
        print(key, f"{rows['compiled'][key] / rows['original'][key] - 1:+.2%}")
