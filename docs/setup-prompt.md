# Setup prompt: from a page to a challenged schema

Paste the block below into an agent session inside the project that holds the app
code. Replace the three values in angle brackets first. It runs `discovery`, then
the two reviewing skills from
[Paldom/grill-my-schema](https://github.com/Paldom/grill-my-schema), stops at every
gate, and takes no git action.

Install both sets of skills before you start:

```bash
npx skills add Paldom/data-discovery-skills
npx skills add Paldom/grill-my-schema
```

```text
/goal Take <page or app> from a data discovery to a reviewed serving schema, using the discovery, grill-my-schema and serving-schema-review skills. App code: <path>. Source tables are reached, read-only, through: <how to query>.

Rules for the whole run:
- Never run git commit or git push. Leave every file in the working tree.
- Read-only on every database: no DDL and no DML against any source.
- A cell is a figure from a query that ran, or UNVERIFIED with the reason. Never a guess.
- When a gate below fails, stop and tell me what is missing. Do not work around it.

Steps, in order:

1. Use the discovery skill: create a data discovery for <page or app>.
   Gate: discovery/ui-spec.md (or discovery/domain-model.md when there is no UI), discovery/evidence.md, discovery/readiness.md and discovery/readiness.csv exist; every component in the spec has a row in the ledger; every UNVERIFIED cell is listed with what it blocks.
   Then show me the readiness table and the schema-contract risk rating, and wait for my go-ahead.

2. Use the grill-my-schema skill on discovery/readiness.md.
   Ask one round at a time. Write each of my answers to discovery/decisions.md as a decision, a gap (owner, date) or a risk.
   Gate: no gap without an owner.

3. Use the discovery skill for its schema phase.
   Gate: discovery/serving-schema.sql and discovery/coverage.md exist; the skill's lint reports no defect; no table that already exists is re-created.

4. Use the serving-schema-review skill on discovery/serving-schema.sql, with the discovery pack as context. Write the review to review.md.
   Gate: review.md holds the findings by severity, the evidence gaps and a verdict.
   If the verdict is fix-first or rework, list the fixes and stop. Do not edit the schema yourself.

5. After I have changed the schema: use the serving-schema-review skill again on discovery/serving-schema.sql, and tell me which tables changed since the reviewed version and which findings that reopens.

Done when review.md says ship, and I have the open items with an owner each.
```

Each step can also be typed on its own:

```text
/discovery create a data discovery for the sales page
/grill-my-schema discovery/readiness.md
/discovery schema
/serving-schema-review discovery/serving-schema.sql
```
