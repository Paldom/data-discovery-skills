# UI spec - Clinic visits page

## Scope

- **Target:** the Clinic visits page, route `/visits` (`app/visits/page.tsx`).
- **Inputs found:** `app/visits/page.tsx`, `lib/metrics.ts`, `data/visits.ts`; warehouse extract
  `warehouse.sql` (SQLite), loaded into a scratch database and queried read-only.
- **Missing:** `data/visits_weekly.json` (imported by `data/visits.ts` line 1, not in the repo) and
  `../../components` (`Tile`, `LineChart`, `Sparkline`, `Donut`, imported by the page, not in the repo).
  Rendering details that live in those components (what `dashedLast`, `highlight="last"`, `chip`
  look like) are therefore described from their props only.
- **Out of scope:** the drill target `/clinics/[clinic]` (linked, no code present); serving tables
  (phase 4, not requested).

## S1. Shell and filters

| Control | Options verbatim (value -> label) | Default | URL parameter | Affects |
|---|---|---|---|---|
| Region select (`<select name="region">`) | `ALL` -> "All regions"; `North` -> "North"; `South` -> "South"; `East` -> "East" | `ALL` (`searchParams.region ?? "ALL"`) | `region` | every component except "Payer mix"; also chooses the plan in "Visits vs plan" |
| Tier select (`<select name="tier">`) | `ALL` -> "All tiers"; `A` -> "Tier A"; `B` -> "Tier B" | `ALL` (`searchParams.tier ?? "ALL"`) | `tier` | every component except "Payer mix" and the plan denominator; passed on in the leaderboard drill link |

Filtering (page.tsx lines 10-12): a row is in scope when `(region === "ALL" || r.region === region) && (tier === "ALL" || r.tier === tier)` - exact, case- and space-sensitive string equality.
No navigation shell is present in the code.

## S2. Vocabularies

| Vocabulary | Values verbatim | Defined in |
|---|---|---|
| Regions | `"North", "South", "East"` | `data/visits.ts` `REGIONS` |
| Tiers | `"A", "B"` (shown as "Tier A", "Tier B") | `data/visits.ts` `TIERS` |
| "All" sentinel | `"ALL"` for both region and tier | `app/visits/page.tsx` lines 8-9, 28, 32; `lib/metrics.ts` `PLAN` key |
| Attainment words | `"on track"`, `"at risk"`, `"behind"` | `lib/metrics.ts` `attainmentChip` |
| Payer channels | `"Commercial"`, `"Public"`, `"Self-pay"` | `data/visits.ts` `payerMix` |

## S3. Pages

### `/visits` - "Clinic visits"

Purpose: weekly visit volume, new patients, no-shows and plan attainment for the last 13 weeks, by region and tier, with a clinic leaderboard.

Common window: `weeks` = the distinct `week_start` values present in the filtered rows, sorted as strings, last 13 (`.slice(-13)`); `cur` = filtered rows in those weeks. The window is "the 13 latest weeks that have any row", not a calendar window and not "complete weeks".

| # | Component | Title verbatim | Measure | Unit / precision | Grain and window | Filters | Interactions / encoding | Real or mock |
|---|---|---|---|---|---|---|---|---|
| 1 | Filter | (select) "All regions" / region names | - | - | - | sends `region` | default `ALL` | vocabulary hard-coded |
| 2 | Filter | (select) "All tiers" / "Tier A" / "Tier B" | - | - | - | sends `tier` | default `ALL` | vocabulary hard-coded |
| 3 | KPI tile | "Visits, last 13 weeks" | sum of `visits` | count, `toLocaleString()` (no decimals, locale grouping) | scope total over `cur` (13 weeks) | region, tier | - | mock: `visits` scaled by `MOCK_SCALE = 0.37` and rounded per row |
| 4 | KPI tile | "New patients" | sum of `new_patients` | count, `toLocaleString()` | scope total over `cur` | region, tier | - | mock JSON, unscaled |
| 5 | KPI tile | "No-show rate" | mean of per-row `noshow_pct` (see F2) | percent, `toFixed(1) + "%"` | per row (clinic x week) averaged over `cur` | region, tier | - | mock JSON, `noshow_pct` parsed from text |
| 6 | Tile caption (note stating a fact) | "average of weekly clinic rates" | describes #5 | - | - | - | - | static text |
| 7 | KPI tile | "4-week growth" | `growth4x4(inScope)` (F3) | percent, `(x * 100).toFixed(1) + "%"` | latest 4 weeks vs the 4 before, over **all** in-scope weeks (`inScope`, not `cur`) | region, tier | - | mock (scaled visits; scale cancels in the ratio except for per-row rounding) |
| 8 | KPI tile | "Visits vs plan" | `visits / planFor(region)` (F4) | percent, `Math.round(ratio * 100) + "%"` (no decimals) | 13-week visits vs a plan constant per region | region (numerator and plan), tier (numerator only) | - | numerator mock (scaled 0.37); plan hard-coded |
| 9 | Status chip on #8 | `attainmentChip(ratio)`: "on track" / "at risk" / "behind" | band of the ratio | word | same as #8 | same as #8 | word chosen by thresholds `ON_TRACK = 0.97`, `AT_RISK = 0.9` | derived |
| 10 | Line chart | "Weekly visits" | sum of `visits` per `week_start` (`byWeek(cur)`) | count | per week, 13 points | region, tier | x = `week_start`, y = `visits`; `dashedLast` - the last point is drawn dashed (what the dash means is not stated in code; see S6 item 4); point order = first-seen order of weeks in the rows, not sorted | mock (scaled) |
| 11 | Donut | "Payer mix" | share per channel | fraction (0.52 etc.); display format lives in `Donut`, not present | static, no period | **none** - ignores region and tier | - | **mock placeholder**: hard-coded `Commercial 0.52, Public 0.31, Self-pay 0.17` "until payer_mix_weekly lands" |
| 12 | Table | caption "Clinic leaderboard"; headers "Clinic", "Tier", "Visits", "Trend" | per clinic: sum of `visits` over `cur` | count, `toLocaleString()` | one row per `clinic` value, 13 weeks, all clinics (no top-N, no pagination) | region, tier | sorted by visits descending (`b.visits - a.visits`), tie order = JS stable sort on first-seen order; rank shown as `{i + 1}. {clinic}`; drill link `/clinics/${clinic}?tier=${tier}` (region **not** passed); "Tier" = tier of the first row seen for the clinic | mock (scaled) |
| 13 | Sparkline in table cell | column "Trend" | the clinic's `visits` of the last 8 rows encountered (`[...last8, r.visits].slice(-8)`) | count | per clinic, last 8 **rows in array order** (not sorted by week) | region, tier | `highlight="last"` marks the last point | mock (scaled) |
| 14 | Freshness footer | "Data through {weeks[weeks.length - 1]}" | latest `week_start` in scope | date string as stored (start of the week, not its end) | - | region, tier (it is the latest week of the filtered rows) | - | derived from mock |

Components: 14

## S4. Formulas

| # | Number | Formula as coded | File / function | Guards |
|---|---|---|---|---|
| F1 | Visits, New patients, leaderboard visits, weekly series | `cur.reduce((s, r) => s + r.visits, 0)`; same with `r.new_patients`; per clinic `acc[clinic].visits += r.visits`; `byWeek`: `out[r.week_start] = (out[r.week_start] ?? 0) + r.visits` | `app/visits/page.tsx` lines 15, 17-23, 36; `lib/metrics.ts` `byWeek` | none; sums every row in scope - a stored rollup row (`clinic = "ALL"`) would be summed with its children |
| F2 | No-show rate | `rates = rows.map(r => parseFloat(r.noshow_pct)).filter(x => !Number.isNaN(x)); return sum(rates) / rates.length` | `lib/metrics.ts` `noShowRate` | NaN rows (NULL, empty, non-numeric) dropped; **no guard for zero rows**: `0 / 0 = NaN`, tile shows `"NaN%"`. Unweighted mean of row rates, not the pooled rate |
| F3 | 4-week growth | `weeks = sorted distinct week_start; cur = sum(visits in weeks.slice(-4)); prior = sum(visits in weeks.slice(-8, -4)); return prior === 0 ? 0 : (cur - prior) / prior` | `lib/metrics.ts` `growth4x4` | prior = 0 (incl. fewer than 5 weeks of data) returns **0**, shown as "0.0%" - indistinguishable from flat. With 5-7 weeks the prior window is partial and no guard says so |
| F4 | Visits vs plan | `ratio = visits / planFor(region)`; `planFor = region => PLAN[region]` | `page.tsx` line 16; `lib/metrics.ts` `planFor` | region not in `PLAN` gives `undefined` -> `NaN` -> "NaN%"; tier filter narrows the numerator but not the plan |
| F5 | Attainment chip | `ratio >= ON_TRACK ? "on track" : ratio >= AT_RISK ? "at risk" : "behind"` | `lib/metrics.ts` `attainmentChip` | NaN falls through to "behind" |
| F6 | Leaderboard sparkline | `last8 = [...last8, r.visits].slice(-8)` per clinic, in row order | `page.tsx` line 20 | depends on input order; nothing sorts by week |
| F7 | Mock scaling | `visits: Math.round(r.visits * MOCK_SCALE)` | `data/visits.ts` `weekly` | applied per row before any sum |

## S5. Data interfaces

| Dataset | Shape today | Grain | Real or mock | Should be fed by |
|---|---|---|---|---|
| `weekly` (`data/visits.ts`) | array of `{ region, clinic, tier, week_start, visits, new_patients, noshow_pct }` from `./visits_weekly.json` (file absent from repo) | one row per clinic x week (implied by the leaderboard and sparkline code; not stated) | **mock**: `visits` multiplied by 0.37 and rounded | warehouse `visits_weekly` joined to `clinic_dim` for `tier` (see evidence) |
| `payerMix` | 3 objects `{ channel, share }`, shares sum to 1.00 | whole business, no period | **mock placeholder** | `payer_mix_weekly` - named in the comment, does not exist in the extract |
| `PLAN` | `{ ALL: 48000, North: 21000, South: 15500, East: 11500 }` | per region, period not stated | constant in code | owner unknown |
| `REGIONS`, `TIERS` | string arrays | - | constant in code | could be the distinct values of `clinic_dim` |

Null conventions in code: `noshow_pct` is text parsed with `parseFloat`; unparseable values are dropped silently. `visits` and `new_patients` are assumed numeric and non-null.

## Constants that change meaning

| Constant | Value | Where | Controls | Owner |
|---|---|---|---|---|
| `ON_TRACK` | `0.97` | `lib/metrics.ts` | chip "on track" at ratio >= 0.97 | unknown |
| `AT_RISK` | `0.9` | `lib/metrics.ts` | chip "at risk" at 0.90 <= ratio < 0.97, else "behind" | unknown |
| `PLAN` | `ALL 48000, North 21000, South 15500, East 11500` (regions sum to 48000) | `lib/metrics.ts` | denominator of "Visits vs plan" | unknown; period (13 weeks? quarter?) not stated |
| `MOCK_SCALE` | `0.37` | `data/visits.ts` | multiplies every `visits` value | to be removed when the feed is wired in |
| Window | `13` weeks (`.slice(-13)`) | `page.tsx` line 13 | all tiles except growth, chart, leaderboard, footer | - |
| Growth windows | last `4` vs previous `4` weeks (`slice(-4)`, `slice(-8, -4)`) | `lib/metrics.ts` `growth4x4` | "4-week growth" | - |
| Sparkline length | `8` points | `page.tsx` line 20 | "Trend" | - |
| Sentinel | `"ALL"` | page and `PLAN` | means "no filter"; also the key of the total plan | - |
| Payer shares | `0.52`, `0.31`, `0.17` | `data/visits.ts` | the whole donut | placeholder |
| Percent scale | `* 100` with `toFixed(1)` / `Math.round` | page | precision of growth (1 dp) and plan (0 dp) | presentation |

## S6. Not decided by the code

1. **Rollup rows.** Whether the feed contains stored total rows (e.g. `clinic = "ALL"`) and whether they must be excluded: every sum (F1) includes them.
2. **Tie-break** in the leaderboard when two clinics have equal visits: today it is input order.
3. **Week order** for the line chart and sparkline: neither sorts by `week_start`; correctness depends on the feed's row order.
4. **Latest complete week.** The window takes the 13 latest weeks with any row; nothing recognises an incomplete or not-yet-loaded last week. `dashedLast` suggests the last week is provisional, but the tiles count it in full.
5. **Week start day and time zone** of `week_start`: not stated.
6. **No-show definition.** Mean of row percentages vs pooled no-shows / booked appointments; the caption commits to "average of weekly clinic rates".
7. **Zero/absent cases:** no rows in scope (no-show shows "NaN%"); prior 4 weeks zero or missing (growth shows "0.0%"); region without a plan.
8. **Plan:** its period, whether it should vary by tier, and who updates it.
9. **Tier of a clinic** when it changes or is recorded twice: the leaderboard shows the first row's tier.
10. **Drill link** passes `tier` but not `region`.
11. **Payer mix** source, period and whether it should follow the filters.
12. **Refresh cadence** and acceptable lateness of the visits feed; who owns it.
