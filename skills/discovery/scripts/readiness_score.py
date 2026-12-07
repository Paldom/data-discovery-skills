#!/usr/bin/env python3
"""Score data readiness per page from a ledger of metrics. Does the arithmetic only.

    readiness_score.py readiness.csv

The ledger is a CSV with the header `page,metric,status,flags`:

    page,metric,status,flags
    /sales,Total volume,direct,
    /sales,Share of market,derive,high-null
    /returns,Refund rate,gap,

status - what it takes to serve the metric from the evidence:
    direct          100  column exists, grain and types match, filter values match as stored
    rename-cast      90  only a rename or a cast
    aggregate-join   70  an aggregation or a join
    derive           50  a pivot or a new derivation
    gap               0  no source, or the evidence for it is UNVERIFIED

flags (semicolon-separated, 5 points each, at most 10 per metric):
    high-null, duplicate-keys, casing, partial-period

`direct` cannot carry `casing` or `duplicate-keys`: a value that needs normalising, or a
table whose key repeats, is not served as stored. On `rename-cast` the `casing` flag
names the reason and costs nothing more.

Prints one row per page and a metric-weighted total. Page coverage says nothing about
how safe the contract is - rate schema-contract risk separately.

Exit codes: 0 = scored, 2 = the ledger is malformed (each problem named by line).
"""

from __future__ import annotations

import csv
import io
import sys
from pathlib import Path

SCORES = {"direct": 100, "rename-cast": 90, "aggregate-join": 70, "derive": 50, "gap": 0}
LAYER = {
    "direct": "direct",
    "rename-cast": "semantic",
    "aggregate-join": "semantic",
    "derive": "semantic",
    "gap": "gap",
}
FLAGS = {"high-null", "duplicate-keys", "casing", "partial-period"}
FLAG_COST, FLAG_CAP = 5, 10
HEADER = ["page", "metric", "status", "flags"]


def read_ledger(text: str, name: str) -> tuple[list[dict], list[str]]:
    rows, problems = [], []
    try:
        lines = list(csv.reader(io.StringIO(text)))
    except csv.Error as exc:
        return [], [f"{name}: not readable as CSV ({exc})"]
    reader = iter(lines)
    header = [cell.strip().lower() for cell in next(reader, [])]
    if header != HEADER:
        return [], [f"{name}:1: header must be exactly {','.join(HEADER)}"]
    seen = set()
    for number, cells in enumerate(reader, start=2):
        if not any(cell.strip() for cell in cells):
            continue
        cells = [cell.strip() for cell in cells] + [""] * (4 - len(cells))
        page, metric, status, raw_flags = cells[:4]
        where = f"{name}:{number}"
        if len(cells) > 4 or not page or not metric:
            problems.append(f"{where}: need page,metric,status,flags (quote a value with a comma)")
            continue
        status = status.lower()
        flags = sorted({f.strip().lower() for f in raw_flags.split(";") if f.strip()})
        if status not in SCORES:
            problems.append(f"{where}: unknown status {status!r} (use: {', '.join(SCORES)})")
            continue
        unknown = [f for f in flags if f not in FLAGS]
        if unknown:
            problems.append(
                f"{where}: unknown flag {unknown[0]!r} (use: {', '.join(sorted(FLAGS))})"
            )
            continue
        if status == "direct" and "casing" in flags:
            problems.append(
                f"{where}: 'direct' with 'casing' - a value that needs normalising is not"
                " served as stored; use rename-cast"
            )
            continue
        if status == "direct" and "duplicate-keys" in flags:
            problems.append(
                f"{where}: 'direct' with 'duplicate-keys' - a table whose key repeats cannot"
                " be served as stored; use aggregate-join once a dedup rule exists, or gap"
            )
            continue
        if (page.lower(), metric.lower()) in seen:
            problems.append(f"{where}: {metric!r} is listed twice for {page}")
            continue
        seen.add((page.lower(), metric.lower()))
        counted = [f for f in flags if not (status == "rename-cast" and f == "casing")]
        score = 0 if status == "gap" else SCORES[status] - min(FLAG_CAP, FLAG_COST * len(counted))
        rows.append({"page": page, "metric": metric, "layer": LAYER[status], "score": score})
    if not rows and not problems:
        problems.append(f"{name}: no metrics listed")
    return rows, problems


def percent(scores: list[int]) -> str:
    value = sum(scores) / len(scores)
    return f"{value:.0f}%" if value == round(value) else f"{value:.1f}%"


def report(rows: list[dict]) -> str:
    pages: dict[str, list[dict]] = {}
    for row in rows:
        pages.setdefault(row["page"], []).append(row)
    lines = [
        "| Page | Metrics | Direct | Semantic layer | Gap | Readiness |",
        "|---|---|---|---|---|---|",
    ]
    for page, items in pages.items():
        count = {layer: sum(r["layer"] == layer for r in items) for layer in LAYER.values()}
        lines.append(
            f"| {page.replace('|', '/')} | {len(items)} | {count['direct']} | {count['semantic']} |"
            f" {count['gap']} | {percent([r['score'] for r in items])} |"
        )
    count = {layer: sum(r["layer"] == layer for r in rows) for layer in LAYER.values()}
    lines.append(
        f"| **All pages** | {len(rows)} | {count['direct']} | {count['semantic']} |"
        f" {count['gap']} | **{percent([r['score'] for r in rows])}** |"
    )
    return "\n".join(lines)


def self_test() -> None:
    good = (
        "page,metric,status,flags\n"
        "/sales,Volume,direct,\n"
        "/sales,Share,derive,high-null; partial-period\n"
        '/sales,"Growth, 4 vs 4",aggregate-join,high-null;casing;duplicate-keys\n'
        "/payer,Mix,gap,high-null\n"
        "/payer,Rank,rename-cast,casing\n"
    )
    rows, problems = read_ledger(good, "t")
    assert not problems, problems
    assert [r["score"] for r in rows] == [100, 40, 60, 0, 90], rows
    out = report(rows)
    assert "| /sales | 3 | 1 | 2 | 0 | 66.7% |" in out, out
    assert "| /payer | 2 | 0 | 1 | 1 | 45% |" in out, out
    assert "| **All pages** | 5 | 1 | 3 | 1 | **58%** |" in out, out
    bad = (
        "page,metric,status,flags\n"
        "/a,M1,drect,\n"
        "/a,M2,direct,casing\n"
        "/a,M3,derive,stale\n"
        "/a,M4,direct,\n"
        "/a,m4,direct,\n"
        "/a,,direct,\n"
        "/a,M5,direct,duplicate-keys\n"
    )
    rows, problems = read_ledger(bad, "t")
    assert [p.split(":")[1] for p in problems] == ["2", "3", "4", "6", "7", "8"], problems
    assert read_ledger("metric,page\n", "t")[1] == [
        "t:1: header must be exactly page,metric,status,flags"
    ]
    assert read_ledger("page,metric,status,flags\n", "t")[1] == ["t: no metrics listed"]
    print("self-test ok")


def main(argv: list[str]) -> int:
    if argv == ["--self-test"]:
        self_test()
        return 0
    if len(argv) != 1 or argv[0].startswith("-"):
        print((__doc__ or "").strip(), file=sys.stderr)
        return 2
    try:
        text = Path(argv[0]).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    rows, problems = read_ledger(text, argv[0])
    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 2
    print(report(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
