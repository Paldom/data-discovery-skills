# The UI spec: what the app shows and what it needs

The spec is the only thing later phases and other people read; they never open the
code. Anything left out does not exist for them. Write it to `discovery/ui-spec.md`.

**Contents:** [Sections](#sections) · [What counts as a component](#what-counts-as-a-component) ·
[Per component](#per-component) · [Constants](#constants-that-change-meaning) ·
[What the code does not decide](#what-the-code-does-not-decide) · [Self-check](#self-check)

## Sections

| # | Section | Holds |
|---|---|---|
| S1 | Shell and filters | navigation, every persistent control with its options verbatim, default, URL parameter and the pages it affects |
| S2 | Vocabularies | one verbatim list per vocabulary (regions, products, periods, status words), with the file that defines it |
| S3 | Pages | per route: purpose in one line, then the component table; ends with "Components: N" |
| S4 | Formulas | every derived number: formula exactly as coded, inputs, guards, file and function |
| S5 | Data interfaces | the shape each dataset has today: keys, nesting, grain, series length, null conventions, real or mock |
| S6 | Not decided by the code | see below |

## What counts as a component

Everything that shows or changes data: a KPI tile, a chart, a mini chart inside a
table cell, a table, a filter, a toggle, a badge, a footnote that states a fact
("data lags by six weeks"), a freshness line. A component that is switched off, hidden
behind a flag or hidden when its value is zero is still a component: list it and say
what hides it.

## Per component

| Field | Record |
|---|---|
| Title | verbatim, as the user reads it |
| Measure | what is counted or summed, in words |
| Unit and precision | from the formatting code (`toFixed(1)` is one decimal; `Math.round` is none) |
| Grain and window | per what, over which period (13 weeks, month to date, rolling 4 against prior 4) |
| Scope and filters | which controls change it, and the parameter each control sends |
| Interactions | sort order, drill target route with its parameters, pagination size |
| Encoding that carries meaning | a dashed last point, a ghosted series, a colour that depends on a threshold |
| Real or mock | where its data comes from today; any scale factor or placeholder applied |

## Constants that change meaning

Every literal that changes a word, a colour, a total or a row count is a data
requirement, wherever it lives - a config file, a helper, or inline in a component.
Record each with its value, where it is defined and what it controls:

- thresholds and bands behind status words and colours;
- goals, plans and budgets kept in code;
- scale or adjustment factors applied to data;
- window sizes (last 13, prior 4), page sizes, top-N cut-offs;
- sentinel values the code treats specially (`-1`, `"ALL"`, `"TOTAL"`, a suffix on an id).

A business constant in code is also an open question: who owns it, and what
updates it?

## What the code does not decide

Close the spec with the questions the code leaves to the data. Never answer them by
guessing; they become probes in the evidence phase.

- which rows form a denominator (which products are "the market"; is a total row among them);
- how ties are broken in any ranking or sorted list;
- what a formula returns when its denominator or its prior period is zero or absent,
  and whether that case shows as 0, as a dash or not at all;
- which day a week starts on, and how "the latest complete period" is recognised;
- whether a total is stored or summed from parts; whether a percentage is recomputed
  or averaged;
- time zone of any date boundary; who refreshes each dataset and how late it may be;
- what feeds every mock or placeholder dataset once it is real.

## Self-check

Before closing the phase:

1. Search the code for each title, option and number quoted in the spec; fix
   anything that does not match character for character.
2. List every numeric literal and every user-facing string in the page, helper,
   config and data files; each one is either in the spec or consciously left out as
   pure presentation.
3. Count the components per page against the code and write the count.
4. Words like "several", "various" and "etc." mean something was skipped. Remove
   the word by listing what it hid.
