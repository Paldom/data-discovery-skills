# Schema design: turning the pack into tables

Run this phase only when asked ("schema", "design the tables"). It reads
`discovery/readiness.md` and writes `discovery/serving-schema.sql` and
`discovery/coverage.md`. It does not apply anything to a database.

**Contents:** [First question](#first-question-who-creates-the-table) ·
[Rules](#rules) · [Table header](#table-header) · [coverage.md](#coveragemd) ·
[Self-check](#self-check) · [Sources](#sources)

## First question: who creates the table?

- **A managed replication creates it** (a lakehouse-to-Postgres sync, for example).
  The table's columns come from the source object and the replica is for reading:
  on the replica you may add indexes and little else. The DDL you write is the
  contract for the source-side serving table; defaults, generated columns and check
  constraints on the replica are not yours to add.
- **Your own loader or the application creates it.** Then the DDL runs where the
  table lives, and constraints are available.

Say which one applies at the top of the file. Tables the application writes are
always the second kind, in a schema of their own.

## Rules

1. **Reuse before create.** List every table that already exists in the target:
   reused as is, extended (emit `ALTER TABLE ... ADD COLUMN` only), or unused and
   why. Never re-create a table that exists.
2. **One grain per table, and the grain is the primary key.** Every key column is
   `NOT NULL`. A row that stands for "all" of a level carries a named value such as
   `'ALL'`, never NULL, and never a unique index over an expression in place of a
   key: a keyed replication leaves rows with a NULL key out, without an error.
3. **Stored parent rows only when the parent is not the sum.** If the source's
   total is pooled or deduplicated upstream, keep its rows beside the children with
   a level column, and state that a query picks exactly one level. If the parent is
   the plain sum, do not store it.
4. **Exact types for anything compared, summed or shown as money or a ratio**:
   fixed-precision numerics, never floating point. A ratio is stored with its
   numerator and denominator, and never as a sum or average of other ratios.
5. **Stored values are what the app sends, character for character.** Normalise
   casing and spelling upstream. List the allowed values in the column comment,
   copied from the evidence - as plain text, with quotes escaped.
6. **Freshness per source.** A small table with one row per source and its
   "data through" value, written by whatever loads the data. One global date
   misleads as soon as two sources lag differently.
7. **No column for a number nobody defines.** Trend arrows, mock scaling and
   display order stay in the app. A column whose source is promised but not yet
   there is nullable and marked as awaiting its source; missing is NULL, never 0.
8. **Application writes get their own tables.** Never a column on a replicated
   table: the next refresh overwrites it. An adjustment on top of replicated
   numbers needs a lifecycle (who sets each state, what retires it once the source
   includes it, or it is counted twice), who made it and when, and a key at the unit
   the action applies to. Reference replicated rows by their business key; a
   foreign key into a table the replication creates later cannot be relied on, so
   plan a check for orphans instead.
9. **Plan the first breaking change now.** Replications carry additive changes
   at best. A rename, a retype or a new grain goes expand, migrate, contract, and
   every table says who is told.

## Table header

```sql
-- Table  : <schema>.<table>      NEW | EXISTING (extended)
-- Serves : <spec components>
-- Source : <object>, created by <managed replication | loader | application>
-- Grain  : one row per <...>     PK: (<columns>)
-- Refresh: <mode, cadence>       Freshness: <source row in the freshness table>
-- Notes  : <rollup rule, dedup rule, columns awaiting a source>
```

Every column gets a trailing comment: meaning, unit, allowed values.

## coverage.md

- **Coverage matrix**: one row per spec component - table and columns, the
  parameters the app sends, and `covered`, `covered when its source lands` or
  `app-side`. No component may be missing.
- **Front-end register**: every calculation that stays in the app, its inputs,
  and whether a named authority defines it. Anything computable from the columns
  that is not listed here belongs in the schema.
- **Open items**: each decision the schema is waiting for, the column it blocks,
  and who owes the answer.

## Self-check

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/ddl_tool.py" lint discovery/serving-schema.sql
python3 "${CLAUDE_SKILL_DIR}/scripts/ddl_tool.py" diff <existing schema .sql> discovery/serving-schema.sql
```

`lint` must report no `defect`; answer every `check` in a comment or fix it.
Run `diff` when the existing schema is available as a file: each existing table
must come out identical or with columns added only.

## Sources

- A primary key is mandatory for a synced table; rows with NULL in key columns are
  excluded; duplicate keys fail the pipeline unless a dedup key is set; direct
  writes are overwritten at the next refresh and only index DDL is allowed on the
  replica; only additive schema changes propagate: Databricks, "Sync data from
  Unity Catalog tables to Lakebase" -
  <https://docs.databricks.com/aws/en/oltp/projects/sync-tables>
- A primary key is unique and not null; two NULLs are not equal in a unique
  constraint: <https://www.postgresql.org/docs/current/ddl-constraints.html>
- Floating-point types are inexact; `numeric` is recommended for monetary amounts:
  <https://www.postgresql.org/docs/current/datatype-numeric.html>
- A foreign key can be added without validating existing rows and validated later:
  <https://www.postgresql.org/docs/current/sql-altertable.html>
- Ratios are non-additive; keep the additive components: Kimball Group -
  <https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/additive-semi-additive-non-additive-fact/>
- Expand, migrate, contract for a breaking change: Danilo Sato, "ParallelChange" -
  <https://martinfowler.com/bliki/ParallelChange.html>
