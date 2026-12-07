# Readiness - Clinic visits page

Inputs: `discovery/ui-spec.md`, `discovery/evidence.md` (cited as E1-E9). Ledger: `discovery/readiness.csv`.

## 1. Summary

Output of `scripts/readiness_score.py discovery/readiness.csv`:

| Page | Metrics | Direct | Semantic layer | Gap | Readiness |
|---|---|---|---|---|---|
| /visits | 15 | 1 | 11 | 3 | 50.7% |
| **All pages** | 15 | 1 | 11 | 3 | **50.7%** |

**Schema-contract risk: High.** Drivers:
- `clinic_dim` - the only source of `tier`, which every tile, the chart and the leaderboard filter on - has 45 rows for 42 keys; the 3 duplicated clinics differ in `tier` and no column can pick a survivor (E2).
- `visits_weekly` mixes two grains: 546 clinic rows and 39 stored `clinic = 'ALL'` rollups. Summing the table as the app does doubles every headline (87,378 vs 43,655), and the rollup itself disagrees with its children once (+68, North, 2026-03-02) (E3).
- Headline numbers without an agreed definition: "Visits vs plan" (plan has no source and no stated period), "No-show rate" (mean of text percentages; no parts exist for a pooled rate) (E6).

**The three things that block the most**
1. **Tier is not trustworthy.** 3 clinics carry two tiers (A and B), 2 more are stored as `B ` and fall out of the app's `tier=B` filter (14 instead of 16 clinics, 14,546 instead of 16,541 visits). Every component under a tier filter is affected (E2, E5).
2. **The `ALL` rollup rows.** Must be excluded from every sum; they cannot be used as region totals because one of 39 is off by 68 (E3).
3. **Plan and payer mix have no source.** "Visits vs plan", its chip and "Payer mix" can only be served from constants in code (E1, E9).

## 2. Per component

| # | Component | Status | Source | Calculation | Filter values |
|---|---|---|---|---|---|
| 1 | Region filter | direct | `visits_weekly.region` | none | `North/South/East` match as stored (E5); `ALL` = no filter |
| 2 | Tier filter | rename-cast | `clinic_dim.tier` | `TRIM(tier)`; dedup of `clinic_dim` needed first | `B` misses `B ` (C06, C24); C07, C19, C33 match both A and B |
| 3 | Visits, last 13 weeks | aggregate-join | `visits_weekly.visits` where `clinic <> 'ALL'`, join `clinic_dim` for tier | sum over 13 weeks; drop `MOCK_SCALE` | all regions today: 43,655 (90.9% of plan) |
| 4 | New patients | aggregate-join | `visits_weekly.new_patients`, same join | sum | latest week 2026-03-30 is all zeros (45 of 45 rows): not loaded, not zero (E4) |
| 5 | No-show rate | derive | `visits_weekly.noshow_pct` (TEXT `d.d%`) | strip `%`, cast, mean over clinic-week rows; ratio-only, no pooled rate possible (E6) | NULL on all 39 `ALL` rows |
| 6 | Caption "average of weekly clinic rates" | (text) | - | matches what the source can support (E9) | - |
| 7 | 4-week growth | derive | `visits_weekly.visits` | `(sum last 4 - sum prior 4) / sum prior 4`; all regions -0.01% | needs 8 weeks; 13 held (E4) |
| 8 | Visits vs plan | gap | numerator as #3; plan: no source | `visits / plan` | tier narrows numerator, not plan |
| 9 | Attainment chip | gap | depends on #8 | thresholds 0.97 / 0.90 | - |
| 10 | Weekly visits | aggregate-join | `visits_weekly.visits` | sum per `week_start`, order by `week_start` | 13 Monday weeks (E4) |
| 11 | Payer mix | gap | none (`payer_mix_weekly` absent) | - | ignores filters today |
| 12a | Leaderboard visits | aggregate-join | `visits_weekly` clinic rows | sum per clinic | - |
| 12b | Leaderboard rank | derive | as 12a | rank over the filtered scope; tie-break needed: C01 and C42 tie at 1,015 (E7) | - |
| 12c | Leaderboard tier | rename-cast | `clinic_dim.tier` | trim; one tier per clinic needed | 3 clinics have two |
| 13 | Trend sparkline | derive | `visits_weekly.visits` | last 8 weeks per clinic **ordered by week_start** | - |
| 14 | Data through | aggregate-join | `MAX(week_start)` | latest week is 2026-03-30, whose `new_patients` is unloaded | - |

## 3. Calculation placement

| Calculation (spec) | Layer | Note |
|---|---|---|
| Exclude `clinic = 'ALL'` rows | source / semantic | one grain per served table; totals summed from clinic rows (E3) |
| Clinic -> tier (dedup, trim) | source | needs a rule from the owner of `clinic_dim`; no tiebreak column exists (E2) |
| F1 sums (visits, new patients, by week, by clinic) | semantic | over clinic rows only |
| F2 no-show rate | semantic | parse text once; if a pooled rate is wanted, no-shows and booked appointments must be added upstream |
| F3 4-week growth | semantic | define the result for prior = 0 / fewer than 8 weeks (today shows 0.0%) |
| F4 visits vs plan | semantic, with plan in configuration | plan values, period and owner needed |
| F5 chip thresholds 0.97 / 0.90 | configuration | owner needed |
| F6 sparkline last 8 | semantic (ordered series) | the app currently relies on row order |
| F7 `MOCK_SCALE` 0.37 | remove | warehouse volumes are unscaled (E9) |
| Leaderboard rank and tie-break | semantic | rank within the filtered scope |
| 13-week window, latest complete week | semantic | needs a "data through" per source and a completeness rule |
| Formatting (`toFixed`, `Math.round`, `toLocaleString`), sort of a ranked list | application | - |

## 4. Sync plan

| Source object | Grain to serve | Mode | Cadence | Notes |
|---|---|---|---|---|
| `visits_weekly` (table) | clinic x week, `clinic <> 'ALL'` | full | unverified - weekly at least | no change feed or restatement evidence (Unverified); latest week arrives partially (`new_patients` = 0), so the trailing weeks must be re-read; the `ALL` rows must be filtered, and the 39 NULL `noshow_pct` go with them |
| `clinic_dim` (table) | clinic | full | unverified | key not unique (45 / 42): a keyed sync on `clinic` fails or keeps an arbitrary copy until a dedup rule exists; `tier` trimmed on the way |
| plan | region (x tier?) x period | - | - | no source |
| `payer_mix_weekly` | - | - | - | absent |

Freshness promised by the page: "Data through {latest week}". Deliverable: the latest week present, but the evidence shows that week incomplete for `new_patients`, so the footer overstates freshness for that tile.

## 5. Gaps

| Gap | Component | Kind | Action | Owner |
|---|---|---|---|---|
| Plan figures | Visits vs plan, chip | no source | land plan per region (and per tier if the tier filter should apply) with its period; until then confirm the code constants | finance / operations planning |
| Plan period and tier handling | Visits vs plan | no agreed definition | decide whether 48,000 is a 13-week plan and what `tier=A` compares against | business owner of the page |
| Payer mix | Payer mix | no source | build / promote `payer_mix_weekly`; decide whether it follows filters | warehouse owner |
| Tier of C07, C19, C33 | all tier-filtered components | no agreed definition | choose one tier per clinic, or add valid-from/to if tier changed over time | owner of `clinic_dim` |
| `B ` spelling | all tier-filtered components | no agreed definition (value normalisation) | trim upstream | owner of `clinic_dim` |
| `ALL` rollup +68 North 2026-03-02 | none if excluded | no agreed definition | confirm which side is right; if the clinic rows miss 68 visits, all sums are low | owner of `visits_weekly` |
| Pooled no-show rate | No-show rate | cannot be re-aggregated | keep "average of weekly clinic rates", or add no-show and booked counts | clinical ops / warehouse owner |
| Latest week completeness | New patients, Data through, Weekly visits | no evidence | provide a load timestamp or completeness flag per week | warehouse owner |

## 6. Unverified

| Cell (evidence) | Blocks |
|---|---|
| Refresh cadence, change feed, restatement of past weeks | choice of incremental vs full sync (planned full) |
| Whether 2026-03-30 is complete; extract date | "Data through", the 13-week window boundary, New patients |
| Time zone of `week_start` | week boundaries |
| Contents of `data/visits_weekly.json` | comparing today's mock numbers with the warehouse |
| Plan figures and period | Visits vs plan, attainment chip |
| Payer mix source | Payer mix |
