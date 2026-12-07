# Evidence: the follow-up queries the generator cannot know

`scripts/profile_sql.py` prints the per-table basics. This file holds the queries
that depend on what those basics reveal, and how to read each result. Replace the
names in `<angle brackets>`; keep every enumeration capped with `LIMIT`.

**Contents:** [Object type and size](#1-object-type-and-size) ·
[Stored rollups](#2-stored-rollups-parent-against-children) ·
[Is a level real](#3-is-a-proposed-level-real) · [Ratio audit](#4-ratio-audit) ·
[Duplicates and tiebreaks](#5-duplicates-hidden-splits-and-tiebreaks) ·
[Zero or missing](#6-zero-or-missing) · [Encoded values](#7-values-encoded-as-text) ·
[Cross-source](#8-cross-source-conformance) · [Claims](#9-testing-a-claim-or-a-rule) ·
[Reading the figures](#reading-the-figures) · [Sources](#sources)

## 1. Object type and size

Run this before any scan. The object type is evidence in its own right: a
replication that applies changes incrementally needs a change feed on its source,
while a full copy only needs the source to be selectable, so whether "incremental"
is even possible is a property of the source object. Record the type; do not infer
it from the name.

```sql
-- lakehouse catalogs with an information schema (Unity Catalog returns MANAGED,
-- EXTERNAL, VIEW, MATERIALIZED_VIEW, STREAMING_TABLE, FOREIGN)
SELECT table_name, table_type
FROM <catalog>.information_schema.tables
WHERE table_schema = '<schema>';

-- PostgreSQL: BASE TABLE, VIEW, FOREIGN; materialized views are listed separately
SELECT t.table_type, t.table_name FROM information_schema.tables AS t WHERE t.table_schema = '<schema>';
SELECT matviewname FROM pg_matviews WHERE schemaname = '<schema>';
-- planner's row estimate (-1 = never analyzed): decide whether a full scan is affordable
SELECT relname, reltuples FROM pg_class WHERE relname = '<table>';
```

On a table too large to scan in full, restrict every query to a stated window
(the latest periods) and write the window into the evidence cell.

## 2. Stored rollups: parent against children

Trigger: the census shows a value such as `ALL`, `TOTAL` or a parent level stored
beside its children, or a level column.

```sql
SELECT p.<period>, p.<group>, p.<measure> AS parent_value, c.children_sum,
       p.<measure> - c.children_sum AS delta
FROM <table> p
JOIN (SELECT <period>, <group>, SUM(<measure>) AS children_sum
      FROM <table>
      WHERE <member> <> '<rollup value>'
      GROUP BY <period>, <group>) c
  ON c.<period> = p.<period> AND c.<group> = p.<group>
WHERE p.<member> = '<rollup value>' AND p.<measure> <> c.children_sum
ORDER BY ABS(p.<measure> - c.children_sum) DESC
LIMIT 20;
```

Also count the parent rows (`SELECT COUNT(*) ... WHERE <member> = '<rollup value>'`),
so "no rows returned" can be told from "nothing was compared"; a parent whose
measure is NULL never appears in the result and needs its own count. Record every delta. Either result is a finding:

- delta of zero: the parent is redundant, and any sum over the whole table counts
  each child twice;
- non-zero delta: the parent is not the sum of what is stored (a hidden split, a
  distinct count, a late correction). Do not decide which side is right; record it.

## 3. Is a proposed level real?

A hierarchy level exists in a source only if its column varies there.

```sql
SELECT COUNT(DISTINCT <level column>) AS distinct_values,
       MIN(<level column>) AS example
FROM <table>;
```

One distinct value means the level is a constant in this source, whatever the
column is called. Run it per source and per tenant or business unit.

## 4. Ratio audit

One row in the evidence for every percentage, share, rate or attainment column.

1. **Are the parts stored at the same grain?** Look for the numerator and the
   denominator in the same table at the same key.
2. **Does the stored ratio agree with its parts, row by row?**

   ```sql
   SELECT COUNT(*) AS rows_checked,
          SUM(CASE WHEN ABS(<ratio> - 100.0 * <numerator> / <denominator>) > 0.05
                   THEN 1 ELSE 0 END) AS disagree
   FROM <table>
   WHERE <denominator> <> 0;
   ```

   When the ratio is stored as a fraction, drop the `100.0 *` and tighten the
   tolerance to `0.0005`; which of the two it is, is itself a figure to record.
3. **What is the parent value?** Compute it both ways and record both, next to the
   stored parent if one exists:

   ```sql
   SELECT 100.0 * SUM(<numerator>) / SUM(<denominator>) AS pooled,
          AVG(<ratio>) AS mean_of_children
   FROM <table>
   WHERE <member> <> '<rollup value>'
   GROUP BY <period>, <group>;
   ```

   The pooled figure is the ratio of the whole. The mean of the children's ratios
   differs from it whenever the children have unequal denominators, and can sit on
   the other side of a threshold. A stored parent that equals the mean is an average
   presented as a total.

Verdict per column: **derivable** (parts present at the same grain, stored value
agrees) or **ratio-only** (parts absent: the column cannot be re-aggregated to any
other level, and no parent value can be computed from the children).

## 5. Duplicates, hidden splits and tiebreaks

When `row_count` exceeds `distinct_keys`:

```sql
-- which other columns differ between the copies of one key?
SELECT COUNT(*) AS duplicated_keys,
       SUM(CASE WHEN variants_a > 1 THEN 1 ELSE 0 END) AS differ_in_a,
       SUM(CASE WHEN variants_b > 1 THEN 1 ELSE 0 END) AS differ_in_b
FROM (SELECT <key columns>, COUNT(DISTINCT <column a>) AS variants_a,
             COUNT(DISTINCT <column b>) AS variants_b
      FROM <table>
      GROUP BY <key columns>
      HAVING COUNT(*) > 1) d;
```

`COUNT(DISTINCT ...)` ignores NULL, so copies that differ only by a missing value
look alike here: compare those columns with `COUNT(*) - COUNT(<column>)` as well.

- Copies identical in every column: plain duplicates; a dedup is safe.
- Copies that differ in a dimension-like column: that column is a hidden split and
  belongs in the key, or the measure has to be summed across it.
- Copies that differ in a measure: the survivor decides the number users see. A
  dedup needs a tiebreak column that **exists** - list the table's columns and
  check. No such column means the rule cannot be written downstream: record it as
  unresolved and name who can add a load timestamp or a version upstream.

## 6. Zero or missing?

```sql
SELECT <period>, COUNT(*) AS row_count,
       SUM(CASE WHEN <measure> = 0 THEN 1 ELSE 0 END) AS zeros
FROM <table>
GROUP BY <period>
ORDER BY <period> DESC
LIMIT 8;
```

Zeros spread thinly are probably real. Zeros that fill a whole period, a whole
segment or every row after a date are a missing-data code: record them as
"not loaded", never as a value of zero.

## 7. Values encoded as text

A number or date kept in a text column needs its exact encoding on record: the
unit sign, the decimal mark, the period format. Sample the distinct shapes rather
than the values:

```sql
SELECT <column>, COUNT(*) AS row_count
FROM <table>
GROUP BY <column>
ORDER BY row_count DESC
LIMIT 10;
```

Record the stored type, one verbatim example, and whether every value follows the
same shape. Text sorts and compares as text: `'9.5%'` is greater than `'12.5%'`.

## 8. Cross-source conformance

When two sources must join or show the same entity:

```sql
SELECT COUNT(*) AS only_in_a
FROM (SELECT DISTINCT <key> FROM <source a>) a
LEFT JOIN (SELECT DISTINCT <key> FROM <source b>) b ON b.<key> = a.<key>
WHERE b.<key> IS NULL;
```

Run it in both directions and list the unmatched values (capped). Check as well
whether a name is unique across parents - if two districts share a name in
different regions, the real key is the pair.

## 9. Testing a claim or a rule

A statement about the data from a colleague, a ticket or an earlier draft is a
hypothesis. For each one, find the cheapest query that could refute it:

| Claim | Query that tests it |
|---|---|
| "The value is calculated upstream" | list the columns; the value must be a stored column of the source named |
| "Dedupe by the newest row" | list the columns; the ordering column must exist and be populated |
| "This level exists for every unit" | section 3, per unit |
| "It is a count" / "it is a percentage" | `MIN`, `MAX` and one verbatim example of the stored values |
| "These two metrics are the same" | compute both for one period and compare |
| "The source is refreshed incrementally" | section 1: object type, then the pipeline's own configuration |

Record the outcome as ADOPT, ADOPT WITH CHANGE or REJECT, with the figure.

## Reading the figures

| Figure | Meaning |
|---|---|
| `row_count` = `distinct_keys`, no NULL key | the key is the grain, on the rows scanned |
| `row_count` > `distinct_keys` | not the grain: go to section 5 |
| a NULL in a key column | rows a keyed replication may leave out without an error |
| `distinct_values` > `distinct_normalized` | one value stored in several spellings: an equality filter silently misses rows |
| `sentinel_like` > 0 | placeholder dates standing in for "unknown": any interval computed from them is absurd |
| thin last period in `latest:` | the newest period is incomplete or is restated later |
| any row from a `dependency:` query | the attribute has several values per key: showing "the" value picks one arbitrarily |

## Sources

- Replication modes and what each needs from its source; rows with a NULL key are
  left out; duplicate keys fail the pipeline unless a dedup key is configured:
  Databricks, "Sync data from Unity Catalog tables to Lakebase" -
  <https://docs.databricks.com/aws/en/oltp/projects/sync-tables>
- `table_type` values in Unity Catalog:
  <https://docs.databricks.com/aws/en/sql/language-manual/information-schema/tables>
- PostgreSQL `information_schema.tables`, `pg_matviews`, and `pg_class.reltuples`
  (an estimate; `-1` when never analyzed):
  <https://www.postgresql.org/docs/current/infoschema-tables.html>,
  <https://www.postgresql.org/docs/current/view-pg-matviews.html>,
  <https://www.postgresql.org/docs/current/catalog-pg-class.html>
- Ratios are non-additive; keep the additive components and compute the ratio
  after summing: Kimball Group, "Additive, Semi-Additive, and Non-Additive Facts" -
  <https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/additive-semi-additive-non-additive-fact/>
- An overall rate is a weighted average of the group rates (the arithmetic behind
  Simpson's paradox): <https://plato.stanford.edu/entries/paradox-simpson/>
- An aggregate that returns an arbitrary value per group:
  <https://www.postgresql.org/docs/current/functions-aggregate.html>
- Profiling task classes (single column, multiple columns, dependencies): Abedjan,
  Golab, Naumann, "Profiling relational data: a survey", VLDB Journal 2015 -
  <https://doi.org/10.1007/s00778-015-0389-y>
- Instructions arriving inside retrieved content, including database rows, as a
  prompt-injection route: risk LLM01 in the OWASP list for LLM applications -
  <https://genai.owasp.org/>
