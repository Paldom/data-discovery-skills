<p align="center">
  <img src="assets/icon.svg" alt="data-discovery-skills icon" width="96"/>
</p>

# Data Discovery Skills

**Before any schema exists, one command in your coding agent records what your app needs, what the tables hold and where they do not meet.**

[What you get](#what-you-get) · [Quick start](#quick-start) · [The pack](#the-pack) · [How it works](#how-it-works) · [What was measured](#what-was-measured) · [Limitations](#limitations)

[![CI](https://github.com/Paldom/data-discovery-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/Paldom/data-discovery-skills/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![skills.sh](https://skills.sh/b/Paldom/data-discovery-skills)](https://skills.sh/Paldom/data-discovery-skills)

> 📂 **App code and source tables** → 🔎 **`discovery`** → 🚦 **every gap, with its figure** → 🧱 **serving tables, when you ask**

`discovery` is an [Agent Skill](https://agentskills.io) for teams building a dashboard or app backend on tables they did not create. It reads the app code, queries the sources read-only and records every gap with a figure from a query that ran; in [measured runs](#what-was-measured) it passed 20 of 20, and the same one-line request without it passed 14 to 18. Install it below, then type `/discovery`.

## What you get

- 🔎 **Every number the UI shows, written down.** Formulas with their guards, thresholds, mock data flagged · [sample](assets/demo/discovery/ui-spec.md)
- 🧪 **Proof of what the source tables hold.** Row counts against distinct keys, rollups reconciled · [sample](assets/demo/discovery/evidence.md)
- 🚦 **The gaps, before any table exists.** Each metric rated from direct to gap · [sample](assets/demo/discovery/readiness.md)
- 🧱 **Serving tables when you ask.** `/discovery schema` writes them: one grain per table, linted DDL
- 🚫 **No guesses.** A figure from a query that ran, or `UNVERIFIED`

## Quick start

You need Node.js for `npx`, a coding agent that loads Agent Skills, and the app code or a written brief. Give the agent a way to query the source tables, such as a read-only login or an extract it can load into a scratch database.

```bash
npx skills add Paldom/data-discovery-skills
```

Then, in your agent, inside the project that holds the app code, name the page or app:

```text
/discovery create a data discovery for the Clinic visits page
```

![A mocked agent session: /discovery finds 45 rows for 42 keys in a lookup table and rates the sample page 50.7% ready](assets/demo.gif)

<sub>Illustrative session compiled from <a href="assets/demo.json">assets/demo.json</a>; nothing was executed. Its figures come from a real run on the sample in <a href="assets/demo/">assets/demo/</a>.</sub>

That is the request behind the [sample project](assets/demo/), a clinic dashboard on two warehouse tables. The skill tells the agent to read the sources and never write to them, and the results land under `discovery/`. The sample's `discovery/readiness.md` opens with this:

| Page | Metrics | Direct | Semantic layer | Gap | Readiness |
| --- | --- | --- | --- | --- | --- |
| /visits | 15 | 1 | 11 | 3 | 50.7% |

**Schema-contract risk: High.** The reasons follow in the same file, each with its figure.

Readiness is the average of a score per metric. A column that can be served as stored scores 100; one that first needs a rename, a join or a derivation (the semantic layer) scores 90 to 50; a gap scores 0. Flagged data problems take up to 10 off a metric. Contract risk is rated apart from it: High means a headline number depends on a table with duplicated keys, or has no agreed definition.

The [skills CLI](https://skills.sh) detects the agents you have installed: Claude Code, Codex, Cursor and more than 70 others.

| Other ways to install | Command |
| --- | --- |
| skills CLI, chosen agents | `npx skills add Paldom/data-discovery-skills -a codex -a pi` |
| GitHub CLI 2.90 or later | `gh skill install Paldom/data-discovery-skills` |
| GitHub CLI, pinned to a release | `gh skill install Paldom/data-discovery-skills discovery --pin <tag>` |
| Claude Code plugin | `/plugin marketplace add Paldom/data-discovery-skills`, then `/plugin install data-discovery-skills@data-discovery-skills` |

## The pack

What it writes under `discovery/`:

| File | Answers | Holds |
| --- | --- | --- |
| `ui-spec.md` | What does the app need? | every component with its measure, grain, window and filters; formulas as coded, with their zero and null guards; every threshold, goal and scale factor; what is mock; what the code leaves undecided |
| `domain-model.md` | What does the data mean? | written instead of the spec when there is a brief and no UI yet: entities, what one row is, terms with two meanings split in two, what must keep its history |
| `evidence.md` | What do the sources prove? | row counts against distinct keys, duplicates, stored rollups reconciled against their children, ratios without their parts, spelling variants a filter would miss; anything not queried is marked `UNVERIFIED` |
| `readiness.md`, `readiness.csv` | What can be served? | each metric rated direct, rename-cast, aggregate-join, derive or gap; a coverage score per page; schema-contract risk rated separately; where each calculation belongs; a sync plan |
| `serving-schema.sql`, `coverage.md` | Which tables? | written only when you ask for the schema phase: the tables, and which component each one feeds |

What the pack caught in the sample project ([all four files](assets/demo/discovery/)):

| Finding | Figure in the pack | What it breaks |
| --- | --- | --- |
| A lookup table whose key repeats | `clinic_dim` has 45 rows for 42 keys, and the copies disagree on `tier` | the tier join counts 46,794 visits where there are 43,655 |
| Stored rollup rows beside their children | 39 rows with `clinic = 'ALL'` among 585 | summing the table doubles every headline: 87,378 against 43,655 |
| One value spelled two ways | 2 clinics store tier `B` with a trailing space | the `tier=B` filter shows 14 of 16 clinics |
| A week loaded only in part | `new_patients` is zero on 45 of 45 rows of the latest week | "Data through" overstates freshness |
| Numbers with no source | no table holds the plan or the payer mix | 3 of 15 metrics are a gap |

## Skills

| Skill | Ask it when | Invoke |
| --- | --- | --- |
| [discovery](skills/discovery/) | You are about to design tables for an app and want the facts first: every number the UI shows, what each source table proves, and which metrics cannot be served yet. | `/discovery create a data discovery for <page or app>` |

## How it works

```mermaid
flowchart LR
    accTitle: discovery turns app code and source tables into facts before any table is designed
    accDescr: discovery specs the UI from the app code, profiles the source tables read-only, rates readiness from the two, and designs serving tables only on request.
    code(["App code"]) -- "1 spec" --> d["discovery"]:::focus
    src[("Source tables")] -- "2 profile, read-only" --> d
    d -- "1" --> spec(["ui-spec.md"])
    d -- "2" --> ev(["evidence.md"])
    d -- "3 rate" --> ready(["readiness.md"])
    d -. "4 design, on request" .-> ddl(["serving-schema.sql"])
    classDef focus fill:#FFE27A,stroke:#232F3E,color:#232F3E
```

The numbers on the arrows are the skill's phases; with a brief and no UI, phase 1 writes `domain-model.md` instead. One command runs phases 1 to 3 and stops; no table is designed until you ask for the schema phase. By the skill's rules, every cell is a figure from a query that ran or is marked `UNVERIFIED` with what is missing, and DDL goes to a file, never to a database.

## From discovery to a reviewed schema

`discovery` stops at the tables. Challenging them is the job of the two skills in [Paldom/grill-my-schema](https://github.com/Paldom/grill-my-schema), which take the pack as context. [docs/setup-prompt.md](docs/setup-prompt.md) has the whole sequence as one paste-ready `/goal` with a gate after each step.

1. **[Required]** Install the skill — `npx skills add Paldom/data-discovery-skills`
2. **[Required]** Run the discovery — `/discovery create a data discovery for <page or app>`
3. **[Optional]** Install the two reviewing skills — `npx skills add Paldom/grill-my-schema`
4. **[Optional]** Have the plan questioned before any table exists — `/grill-my-schema discovery/readiness.md`
5. **[Required]** Design the tables from the pack — `/discovery schema`
6. **[Optional]** Have the result reviewed — `/serving-schema-review discovery/serving-schema.sql`

## What was measured

Runs that passed, from the same one-line request with and without the skill:

| Model, round | Without the skill | With `discovery` |
| --- | ---: | ---: |
| Opus 5.5, round 1 | 18 of 20 | **20 of 20** |
| Opus 5.5, round 2 | 14 of 20 | **20 of 20** |
| Haiku 5.5, round 1 | 14 of 20 | **20 of 20** |
| Haiku 5.5, round 2 | 15 of 20 | **20 of 20** |

<sub>4 cases, 5 runs each per arm, graded by deterministic checks for facts planted in the fixtures · 2026-12-04, this repo's live harness on Claude Code 2.1.322 · every record, including the earlier rounds: <a href="skills/discovery/evals/evidence.jsonl">evals/evidence.jsonl</a>, where Haiku 5.5 appears under its alias <code>haiku</code> · method: <a href="docs/evals.md">docs/evals.md</a></sub>

Round 1 on Opus 5.5 is no measured effect; the other three measurements say the skill helps. Round 2 followed the rewording of one query and one citation in a reference file. A strong model usually produces a complete data discovery from one line and sometimes returns a shallow one, missing thresholds, formula guards and key counts. The skill removes that variance.

Routing, whether the skill is loaded when it should be, was judged on a sealed set of prompts the author never saw:

| 8 of 8 | 0 of 8 |
| :---: | :---: |
| sealed prompts where it should load, and did | sealed prompts where it should not load, and did |

All three measurements read the same. The last was on 2026-12-05, after a schema-review skill moved from this repo to [Paldom/grill-my-schema](https://github.com/Paldom/grill-my-schema); of the 10 tuning prompts where it should load, that one missed 1.

These numbers describe two models, one harness and this repo's four cases.

## Limitations

| Use it when | Look elsewhere when |
| --- | --- |
| You are about to design serving tables for a dashboard or an app on tables someone else built | You want an existing schema challenged or reviewed: that is [Paldom/grill-my-schema](https://github.com/Paldom/grill-my-schema) |
| You have the app code or a written brief, and a way to query the sources | You are searching a data catalog for a table |

- Without a way to query the sources, every evidence cell is written as `UNVERIFIED`. The skill does not guess.
- Read-only is an instruction to the agent, not a lock. Connect it with a read-only login.
- It stops at a file of DDL. It does not create tables, load data or build the sync.
- Measured on Opus 5.5 and Haiku 5.5 in Claude Code only. Other agents and models are not measured.
- A strong model often does this unaided: round 1 on Opus 5.5 showed no measured effect.

## Contributing and support

Working on this repo with an agent: it is agent-native. Canonical agent instructions live in [AGENTS.md](AGENTS.md) (CLAUDE.md imports it), hooks validate and lint every write, `make check` runs the full gate, and CI enforces the same on every PR. `make hooks` installs the commit-time layer. Maintainers drive sessions with their own gitignored `.local/PROMPT.md`.

### Repository structure

```
skills/                  # distributed skills, one folder per skill (SKILL.md + evals/ + scripts/)
assets/                  # icon, demo and social card with their sources, sample project
docs/                    # authoring guide, eval methodology, README standard, deployment
scripts/                 # the gate: validator, eval scorer, live eval harness, self-checks
skills.sh.json           # skills.sh repo-page customization (groupings)
.claude/                 # agentic dev setup: hooks + bundled add-skill / publish-repo skills
.claude-plugin/          # plugin + marketplace manifests (makes this repo installable)
.local/                  # gitignored working area: sources, research, PROMPT.md
```

| To | Start with |
| --- | --- |
| Propose or change a skill | [CONTRIBUTING.md](CONTRIBUTING.md): the skill-proposal process and the PR checklist. The bundled `add-skill` skill walks the eval-first workflow in [docs/skill-authoring.md](docs/skill-authoring.md) |
| Change this README or its visuals | [docs/readme-standard.md](docs/readme-standard.md) for the shape, [assets/README.md](assets/README.md) to re-render after a change to the skill |
| Ask a question or report a bug | [SUPPORT.md](SUPPORT.md) and the [issue templates](../../issues/new/choose) |
| Report a security concern | [SECURITY.md](SECURITY.md), never a public issue |
| Know the ground rules | [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) |

## License

[MIT](LICENSE) © 2026 Paldom

<!-- attribution:start -->
---

[![Built with skillskit](https://img.shields.io/badge/built%20with-skillskit-F5A623)](https://github.com/Paldom/skillskit)

Scaffolded with [skillskit](https://github.com/Paldom/skillskit) — eval-first Agent
Skills tooling. This line is yours to delete; nothing checks for it.
<!-- attribution:end -->
