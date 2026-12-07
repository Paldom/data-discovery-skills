#!/usr/bin/env python3
"""Print the proof queries for one candidate table. Generates SQL; runs nothing.

    profile_sql.py --table sales.gold.orders_daily --key store_id,order_date \\
        --date order_date --metric units,net_amount --enum channel,status \\
        --fd store_id:district --since order_date:2026-09-01

Each statement is labelled with the evidence it produces. Run them with whatever
client reaches the warehouse, and record the figures - not the rows.

The SQL is the common subset of the LIMIT family (PostgreSQL, Databricks SQL,
Snowflake, BigQuery, DuckDB, SQLite): no dialect flag is needed. Names are
checked, never quoted: a name that is not a plain identifier is refused, because
table and column names often arrive from catalog metadata, which is untrusted
text. Quote such a name yourself in the printed SQL.

`--since COLUMN:YYYY-MM-DD` restricts every statement to rows from that date on. Use
it on any table too large to scan whole: the window is printed in the header, and it
belongs in the evidence next to every figure it produced.

Exit codes: 0 = SQL printed, 2 = bad arguments.
"""

from __future__ import annotations

import argparse
import re
import sqlite3
import sys
from datetime import date

IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_$]*")
# Dates far outside any business calendar are placeholders for "unknown".
SENTINEL_LOW, SENTINEL_HIGH = "1901-01-01", "9000-01-01"


class UsageError(Exception):
    pass


def ident(name: str, what: str) -> str:
    if not IDENT_RE.fullmatch(name):  # fullmatch: `$` alone would accept a trailing newline
        raise UsageError(
            f"{what} {name!r} is not a plain identifier - quote it yourself in the printed "
            "SQL; names taken from catalog metadata are never passed through"
        )
    return name


def columns(raw: str | None, what: str) -> list[str]:
    names = [part.strip() for part in (raw or "").split(",") if part.strip()]
    if len(set(names)) != len(names):
        raise UsageError(f"{what}: a column is listed twice")
    return [ident(name, what) for name in names]


def table_name(raw: str) -> str:
    parts = raw.split(".")
    if not 1 <= len(parts) <= 3:
        raise UsageError("--table takes [catalog.][schema.]table")
    return ".".join(ident(part, "--table part") for part in parts)


def nulls(col: str) -> str:
    return f"SUM(CASE WHEN {col} IS NULL THEN 1 ELSE 0 END) AS {col}_nulls"


def build(
    table: str,
    key: list[str],
    dates: list[str],
    metrics: list[str],
    enums: list[str],
    fds: list[tuple[str, str]],
    limit: int,
    since: tuple[str, str] | None = None,
) -> list[tuple[str, str, str]]:
    """Return (label, why, sql) triples in the order they should be run."""
    keys = ", ".join(key)
    if since:  # the window becomes the relation every statement reads
        table = f"(SELECT * FROM {table} WHERE {since[0]} >= '{since[1]}') w"  # noqa: S608
    out = [
        (
            "grain",
            "row_count must equal distinct_keys, or the key is not the grain",
            # Every name interpolated in this function has passed IDENT_RE, and this
            # file prints SQL text for a person or agent to run: it executes none of it.
            f"SELECT (SELECT COUNT(*) FROM {table}) AS row_count,\n"  # noqa: S608
            f"       (SELECT COUNT(*) FROM (SELECT DISTINCT {keys} FROM {table}) k)"
            " AS distinct_keys;",
        ),
        (
            "duplicates",
            "the keys that repeat - then check whether the copies carry different values",
            f"SELECT {keys}, COUNT(*) AS copies\nFROM {table}\nGROUP BY {keys}\n"
            f"HAVING COUNT(*) > 1\nORDER BY copies DESC\nLIMIT 20;",
        ),
        (
            "null-keys",
            "a NULL key member is a row a keyed sync can drop or duplicate",
            "SELECT " + ",\n       ".join(nulls(col) for col in key) + f"\nFROM {table};",
        ),
    ]
    for col in dates:
        out.append(
            (
                f"coverage:{col}",
                "first and last period, period count, and placeholder dates standing in for"
                " unknown",
                f"SELECT MIN({col}) AS first_value, MAX({col}) AS last_value,\n"
                f"       COUNT(DISTINCT {col}) AS distinct_values,\n"
                f"       SUM(CASE WHEN {col} < '{SENTINEL_LOW}' OR {col} > '{SENTINEL_HIGH}'"
                f" THEN 1 ELSE 0 END) AS sentinel_like,\n       {nulls(col)}\nFROM {table};",
            )
        )
        out.append(
            (
                f"latest:{col}",
                "row counts of the most recent periods - a thin last period is incomplete"
                " or restated",
                f"SELECT {col}, COUNT(*) AS row_count\nFROM {table}\nGROUP BY {col}\n"
                f"ORDER BY {col} DESC\nLIMIT 8;",
            )
        )
    for col in metrics:
        out.append(
            (
                f"metric:{col}",
                "null rate, zero rate and range - is 0 a real zero or a missing-data code?",
                f"SELECT COUNT(*) AS row_count, {nulls(col)},\n"
                f"       SUM(CASE WHEN {col} = 0 THEN 1 ELSE 0 END) AS {col}_zeros,\n"
                f"       MIN({col}) AS min_value, MAX({col}) AS max_value\nFROM {table};",
            )
        )
    for col in enums:
        out.append(
            (
                f"census:{col}",
                "stored values verbatim with counts, capped - compare with the expected set",
                f"SELECT {col}, COUNT(*) AS row_count\nFROM {table}\nGROUP BY {col}\n"
                f"ORDER BY row_count DESC, {col}\nLIMIT {limit};",
            )
        )
        out.append(
            (
                f"drift:{col}",
                "distinct_values above distinct_normalized means casing or whitespace"
                " variants of one value",
                f"SELECT COUNT(DISTINCT {col}) AS distinct_values,\n"
                f"       COUNT(DISTINCT UPPER(TRIM({col}))) AS distinct_normalized,\n"
                f"       {nulls(col)},\n"
                f"       SUM(CASE WHEN TRIM({col}) = '' THEN 1 ELSE 0 END) AS {col}_empty\n"
                f"FROM {table};",
            )
        )
    for left, right in fds:
        out.append(
            (
                f"dependency:{left}->{right}",
                f"any row returned means {right} is not determined by {left}",
                f"SELECT {left}, COUNT(DISTINCT {right}) AS variants\nFROM {table}\n"
                f"GROUP BY {left}\nHAVING COUNT(DISTINCT {right}) > 1\n"
                f"ORDER BY variants DESC\nLIMIT 20;",
            )
        )
    return out


def render(
    table: str, key: list[str], queries: list[tuple[str, str, str]], since: tuple[str, str] | None
) -> str:
    window = f", rows with {since[0]} >= {since[1]} only" if since else ", all rows"
    head = [
        f"-- profile of {table}, candidate key ({', '.join(key)}){window}",
        "-- Record figures, not rows. A statement that cannot run is written down as",
        "-- UNVERIFIED with its error; its cell is never filled with a guess.",
    ]
    body = [f"\n-- [{label}] {why}\n{sql}" for label, why, sql in queries]
    return "\n".join(head + body) + "\n"


def parse(
    argv: list[str],
) -> tuple[str, list[str], list[tuple[str, str, str]], tuple[str, str] | None]:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    parser.add_argument("--table", required=True, help="[catalog.][schema.]table")
    parser.add_argument("--key", required=True, help="candidate key columns, comma-separated")
    parser.add_argument("--date", help="date or period columns")
    parser.add_argument("--metric", help="numeric measure columns")
    parser.add_argument("--enum", help="filter columns holding a small set of text values")
    parser.add_argument(
        "--fd",
        action="append",
        default=[],
        metavar="KEY:ATTR",
        help="check that ATTR has one value per KEY (repeatable)",
    )
    parser.add_argument("--limit", type=int, default=50, help="cap for value lists (1-1000)")
    parser.add_argument(
        "--since", metavar="COLUMN:YYYY-MM-DD", help="profile only rows from this date on"
    )
    args = parser.parse_args(argv)
    table = table_name(args.table)
    key = columns(args.key, "--key")
    if not key:
        raise UsageError("--key needs at least one column")
    if not 1 <= args.limit <= 1000:
        raise UsageError("--limit must be between 1 and 1000")
    fds = []
    for pair in args.fd:
        left, sep, right = pair.partition(":")
        if not sep:
            raise UsageError(f"--fd {pair!r}: write KEY:ATTR")
        fds.append((ident(left.strip(), "--fd"), ident(right.strip(), "--fd")))
    since = None
    if args.since:
        col, sep, day = args.since.partition(":")
        try:
            valid = bool(sep) and date.fromisoformat(day).isoformat() == day
        except ValueError:
            valid = False
        if not valid:
            raise UsageError(f"--since {args.since!r}: write COLUMN:YYYY-MM-DD")
        since = (ident(col.strip(), "--since"), day)
    queries = build(
        table,
        key,
        columns(args.date, "--date"),
        columns(args.metric, "--metric"),
        columns(args.enum, "--enum"),
        fds,
        args.limit,
        since,
    )
    return table, key, queries, since


def self_test() -> None:
    """Run the generated SQL on a table with one of each defect and check the figures."""
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE t (site TEXT, wk TEXT, grp TEXT, qty INTEGER, eta TEXT)")
    db.executemany(
        "INSERT INTO t VALUES (?, ?, ?, ?, ?)",
        [
            ("A", "2026-01-05", "North", 5, "2026-02-01"),
            ("A", "2026-01-05", "North", 7, "2026-02-01"),  # duplicate key, other value
            ("B", "2026-01-05", "NORTH ", 0, "1900-01-01"),  # casing drift, sentinel date
            (None, "2026-01-12", "South", None, "2026-02-09"),  # null key, null metric
            ("B", "2026-01-12", "South", 3, "2026-02-09"),
            ("B", "2026-01-19", "North", 4, "2026-02-16"),  # B is in two groups
        ],
    )
    _, _, queries, _ = parse(
        [
            "--table",
            "t",
            "--key",
            "site,wk",
            "--date",
            "eta",
            "--metric",
            "qty",
            "--enum",
            "grp",
            "--fd",
            "site:grp",
        ]
    )
    got = {label: db.execute(sql.rstrip(";")).fetchall() for label, _, sql in queries}
    assert got["grain"] == [(6, 5)], got["grain"]
    assert got["duplicates"] == [("A", "2026-01-05", 2)], got["duplicates"]
    assert got["null-keys"] == [(1, 0)], got["null-keys"]
    assert got["coverage:eta"][0][3] == 1, got["coverage:eta"]  # one sentinel date
    assert got["metric:qty"] == [(6, 1, 1, 0, 7)], got["metric:qty"]
    assert got["drift:grp"][0][:2] == (3, 2), got["drift:grp"]
    assert [row[0] for row in got["dependency:site->grp"]] == ["B"], got["dependency:site->grp"]
    _, _, windowed, since = parse(["--table", "t", "--key", "site,wk", "--since", "wk:2026-01-12"])
    assert since == ("wk", "2026-01-12")
    assert db.execute(windowed[0][2].rstrip(";")).fetchall() == [(3, 3)], "window not applied"
    for bad in (
        "wk",
        "wk:yesterday",
        "wk:2026-01-12' OR '1'='1",
        "w k:2026-01-12",
        "wk:2026-01-12\n",
        "wk:2026-99-99",
    ):
        try:
            parse(["--table", "t", "--key", "k", "--since", bad])
        except UsageError:
            continue
        raise AssertionError(f"accepted unsafe window {bad!r}")
    for bad in ("t; DROP TABLE x", 'a"b', "a.b.c.d", "1abc", "", "t\n", "t\n; DROP TABLE x"):
        try:
            parse(["--table", bad, "--key", "k"])
        except UsageError:
            continue
        raise AssertionError(f"accepted unsafe table name {bad!r}")
    try:
        parse(["--table", "t", "--key", "k, k"])
    except UsageError:
        pass
    else:
        raise AssertionError("accepted a repeated key column")
    print("self-test ok")


def main(argv: list[str]) -> int:
    if argv == ["--self-test"]:
        self_test()
        return 0
    try:
        table, key, queries, since = parse(argv)
    except UsageError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    sys.stdout.write(render(table, key, queries, since))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
