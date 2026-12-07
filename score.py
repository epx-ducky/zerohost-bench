"""Scores one or more result files: correct / asked per benchmark, per run (label + skill).

Usage: python score.py results.jsonl [more.jsonl …]
"""

import json
import sys
from collections import defaultdict

BENCHES = ("mmlu_pro", "aime2025", "livecodebench")


def score(lines):
    runs = defaultdict(lambda: {b: [0, 0] for b in BENCHES})
    for line in lines:
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if r.get("benchmark") not in BENCHES:
            continue
        cell = runs[(r.get("label") or r.get("model"), r.get("skill") or r.get("faehigkeit") or "none")][r["benchmark"]]
        cell[0] += bool(r.get("correct"))
        cell[1] += 1
    return runs


def main(paths):
    lines = [line for p in paths for line in open(p, encoding="utf-8")]
    runs = score(lines)
    print(f"{'run':40} " + " ".join(f"{b:>14}" for b in BENCHES) + f" {'total':>10}")
    for (label, skill), cells in sorted(runs.items()):
        ok, n = sum(c[0] for c in cells.values()), sum(c[1] for c in cells.values())
        cols = " ".join(f"{f'{c[0]}/{c[1]}' if c[1] else '–':>14}" for c in cells.values())
        print(f"{f'{label} [{skill}]':40} {cols} {f'{ok}/{n}':>10}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
