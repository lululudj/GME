"""Recalculate GME 30.0 metrics from anonymous records with Python 3.10+."""
from pathlib import Path
import csv

def summarize(path):
    with path.open(encoding="utf-8", newline="") as file:
        records = list(csv.DictReader(file))
    modes = ("small", "expanded", "birth", "repair", "both")
    assert len(records) == 24 * len(modes)
    for mode in modes:
        rows = [r for r in records if r["mode"] == mode]
        assert [int(r["id"]) for r in rows] == list(range(1, 25))
        assert all(float(r["seconds"]) > 0 and 0 <= int(r["tokens"]) <= 48 for r in rows)
        def fraction(key, subset=rows):
            values = [int(r[key]) for r in subset if r[key] != ""]
            assert values and set(values) <= {0, 1}
            return f"{sum(values)}/{len(values)}"
        rate = sum(int(r["tokens"]) for r in rows) / sum(float(r["seconds"]) for r in rows)
        print(mode, fraction("pass"), fraction("pass", rows[18:]), fraction("first"),
              fraction("clean3"), fraction("trained3"), fraction("novel3"), fraction("novel1"), f"{rate:.2f}")

if __name__ == "__main__":
    print("arm pass blind first clean3 seen3 new3 new1 tokens/s")
    summarize(Path(__file__).with_name("trials.csv"))
