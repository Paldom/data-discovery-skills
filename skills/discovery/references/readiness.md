# Readiness: binding what the app needs to what the sources prove

Inputs are `discovery/ui-spec.md` - or `discovery/domain-model.md` when discovery
started from a brief, in which case each competency question and each measure in
the glossary takes the place of a component - and `discovery/evidence.md`. The report may cite
only what the evidence contains: a column that was never profiled, or a remark in
the code, is not evidence. Outputs are `discovery/readiness.md` and the ledger
`discovery/readiness.csv`.

**Contents:** [Status per metric](#status-per-metric) · [The ledger](#the-ledger-and-the-score) ·
[Contract risk](#schema-contract-risk) · [Calculation placement](#calculation-placement) ·
[Sync plan](#sync-plan) · [Gaps](#gaps) · [Report sections](#report-sections) · [Sources](#sources)

## Status per metric

One row per spec component that shows a number.

| Status | When | Layer |
|---|---|---|
| `direct` | the column exists, the table's grain equals the component's grain, types map one to one, and the filter values the app sends match the stored values as they are | none |
| `rename-cast` | only a rename, a cast or a value normalisation is needed | semantic |
| `aggregate-join` | a sum over a finer grain, or a join | semantic |
| `derive` | a pivot, a window, a rank or any new formula | semantic |
| `gap` | no source, or no evidence | - |

Rules that decide the hard cases:

- A stored value that differs from what the app sends only by casing or spacing is
  not `direct`: an equality filter returns nothing.
- A table finer than the component is not `direct`, even if every column exists.
- A count of distinct things cannot be summed from finer distinct counts. Without a
  source at the level of the things themselves, it is a `gap`.
- A stored ratio without its numerator and denominator cannot be re-aggregated to
  another level. If the component needs another level, it is a `gap`.
- A rank stored over one scope is not the rank inside another scope: `derive`.
- An evidence cell marked `UNVERIFIED` is a `gap`, whatever the column list suggests.
- "Calculated upstream", in a comment or a ticket, is a claim. If the evidence shows
  no such column, the metric is `derive` at best.
- A source that exists but not where the app will read it (another catalog, another
  environment) is a `gap` whose action is "promote", not "build".

## The ledger and the score

```csv
page,metric,status,flags
/sales,Units shipped,aggregate-join,duplicate-keys
/sales,Share of market,derive,
/sales,Returns,gap,
```

`flags` (semicolon-separated): `high-null`, `duplicate-keys`, `casing`,
`partial-period`. Then:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/readiness_score.py" discovery/readiness.csv
```

It prints the per-page table (100 / 90 / 70 / 50 / 0 for the five statuses, minus 5
per flag up to 10; `casing` on `rename-cast` is not counted twice) and refuses
`direct` with `casing` or `duplicate-keys`, unknown words and repeated metrics. Paste its output
into the report; do not compute the percentages by hand.

## Schema-contract risk

Rated separately from coverage, because a page can be 90% covered by tables nobody
can safely serve.

| Rating | When |
|---|---|
| High | any table a headline number depends on has duplicated keys, an unproven grain, or no way to pick between conflicting copies; or a headline number is recomputed with no agreed definition |
| Medium | those problems exist only under secondary components; or types need lossy mapping; or values need normalising on the way |
| Low | every served table has a proven grain and stored values the app can use as they are |

State the drivers next to the rating.

## Calculation placement

One row per calculation in the spec's formula section: where it should live.

| Layer | Belongs there |
|---|---|
| source or semantic layer | anything that defines a number: ratios from summed parts, shares, ranks over the filter scope, growth, parent totals |
| configuration | business constants: thresholds, goals, cut-offs - with an owner |
| application | formatting, sorting a list already ranked, chart assembly, state in the URL |

A parent ratio is computed from summed parts, never as a mean of child ratios; a
rank is computed over the scope the user filtered to.

## Sync plan

One row per table to be served: source object, grain, mode, cadence.

- An incremental mode needs a change feed on the source object. Plan `incremental`
  only where the evidence shows one **and** shows the rows are not restated; write
  `unverified` where the feed was not checked; otherwise `full`.
- A source whose recent periods change after the fact needs a full copy or a
  re-read of the trailing periods. Appending only keeps stale numbers.
- A view computes on read: it has no feed of its own.
- Rows with a NULL in a key column, and duplicate keys, do not survive a keyed
  replication unchanged. Carry both findings from the evidence into the plan.
- State the freshness each page was promised next to what the mode can deliver;
  where they differ, that is a gap.

## Gaps

| Gap | Component | Kind | Action | Owner |
|---|---|---|---|---|

Kind is one of: no source · not promoted · no evidence (unverified) · no agreed
definition · cannot be re-aggregated.

## Report sections

1. Summary: coverage from the script, the contract-risk rating with its drivers, the
   three things that block the most.
2. Per page: the component table with status, source, calculation, filter values.
3. Calculation placement.
4. Sync plan.
5. Gaps, with an owner each.
6. Unverified: every cell carried over from the evidence, and what it blocks.

## Sources

- Replication modes and their requirements (a full copy only needs the source to be
  selectable; incremental modes need a change data feed); rows with NULL key columns
  are left out; duplicate keys fail the pipeline unless a dedup key is configured;
  only additive schema changes propagate: Databricks, "Sync data from Unity Catalog
  tables to Lakebase" - <https://docs.databricks.com/aws/en/oltp/projects/sync-tables>
- Ratios are non-additive; store the additive components and divide after summing:
  Kimball Group -
  <https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/additive-semi-additive-non-additive-fact/>
- An overall rate is a weighted average of the group rates, so an unweighted mean of
  group percentages differs from it when group sizes differ:
  <https://plato.stanford.edu/entries/paradox-simpson/>
- Declare the grain first; do not mix grains in one table: Kimball Group -
  <https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/grain/>
