# The domain model: when discovery starts from a brief

Write it to `discovery/domain-model.md`, in the shape at the end of the seven checks.

**Contents:** [What this model is](#what-this-model-is-and-is-not) ·
[Entity kinds](#entity-kinds) · [The seven checks, worked](#the-seven-checks-worked) ·
[Questions that change a model](#questions-that-change-a-model-most) ·
[From this file to tables](#from-this-file-to-tables) ·
[Formal vocabularies](#mapping-to-formal-vocabularies) · [Sources](#sources)

Examples use one invented domain throughout: a hotel group with bookings, rooms,
rate plans and a nightly occupancy report.

## What this model is, and is not

"Ontology" and "data model" get used for five different artifacts. Name the one
being asked for before starting, because each is checked differently.

| Artifact | Holds | Checked by |
|---|---|---|
| Taxonomy | broader / narrower terms | does every term have one parent |
| **Conceptual model (this skill)** | entities, what a row means, definitions, owners, typed relationships, rules in words | do the owners agree with every sentence |
| Knowledge graph | the actual records, linked | are the links right |
| Semantic layer | metrics, dimensions and joins as executable definitions | does the number match the definition |
| Operational model | actions, who may take them, on what | was the action allowed |

A conceptual model states what "occupancy" means and who owns the word. It does not
compute occupancy, and it does not decide who may close a room. Keep the three
apart: a correct formula, an agreed definition and a permitted action each fail in
their own way.

## Entity kinds

| Kind | One row is | Changes how | Watch for |
|---|---|---|---|
| reference | one thing that exists (a room, a hotel) | overwritten by its writer, or versioned | a label used as the key; an attribute that is really history |
| event | one thing that happened (a check-in) | append-only | two events sharing one date column |
| periodic snapshot | the state of one thing at the end of one period (a room-night) | append-only per period | a "current" table mistaken for history |
| lifecycle | one thing moving through stages (a booking: made, confirmed, stayed, billed) | one row updated as stages complete | a stage with no named mover |
| versioned | one value as it stood from a date (a rate plan's price) | a new dated row per change | overwriting, which destroys every past answer |
| action | one decision a user took (an upgrade granted) | append-only, with who and when | keyed at the screen's grain instead of the unit acted on |
| overlay | a user's correction on top of data someone else writes | until retired | nothing retires it, so it is counted twice once the source catches up |
| registry | a list this system keeps about other things (which report reads which entity) | maintained by hand | drifting from what it describes |

Three of these follow the classic fact-table types (event, periodic snapshot,
lifecycle), and "versioned" is the type-2 treatment of a changing attribute.

## The seven checks, worked

Each row shows the sentence in a brief, the reading that goes wrong, and what the
model records instead.

| Check | The brief says | The wrong reading | The model records |
|---|---|---|---|
| Same word, two meanings | "Revenue per room" appears in the sales deck and in the finance pack | one term `revenue_per_room` | two terms, one per formula, each naming the other under *Not to be confused with*; an OPEN decision on which one the screen shows |
| Time words | "March bookings" | one `booking_month` | `booked_date` (when the booking was made) and `stay_date` (the night stayed), each with its calendar; the report states which one it buckets by |
| Things that get revised | "Rate plans are repriced each season; guests pay the rate they booked at" | `rate_plan.price`, overwritten | `rate_plan_price` versioned by `valid_from`; the booking keeps the price it was made at |
| Unit an action applies to | "Staff can move a group booking to another hotel"; the group's rooms are contracted together | a move per room-night, because the occupancy screen is per room-night | the action is keyed at the group booking, the unit that cannot be divided; if the allocation tool proposes moves in room-nights, that mismatch is an OPEN decision |
| Unknown is not zero | "Occupancy = rooms sold / rooms available"; a hotel under renovation has none available | 0% occupancy | *Unknowns* row: no rooms available, so occupancy is unknown and is shown as such, never 0 |
| Identity | "Rooms are known by the number on the door"; numbers are reassigned after refurbishment | door number as the key | a stable room key; the door number is a display attribute with its own history |
| Writers and movers | "A booking marked 'held' is released after 24 hours" | a `held` status and nothing else | *States* row: who sets it, what clears it; if nothing was said, an OPEN decision with an owner |

The same seven questions apply to the glossary: a metric is a term with a formula
in words, a unit, an owner and a status.

## Questions that change a model most

Ask these of the people, not of the documents, in roughly this order:

1. Which calendar does each number roll up on - and is it the same one for every
   team that quotes the number?
2. Who writes each entity: the upstream pipeline, this application, or another
   team's system? Two writers on one entity is a finding.
3. What is the smallest unit someone acts on, and does the system that feeds
   proposals use the same unit?
4. When this value changes, does anyone need the old one?
5. Is an empty value from upstream "unknown" or "zero"?
6. Do we copy shared reference data or enrich it in place - and who keeps a copy
   in step?
7. What does the user see when the source is a day, a week or a month behind?
8. Which rule becomes a stored value, which a status, and which a check?

Expect two rounds per answer. Calendar and target semantics come back slowly and
partially; access to the source systems is itself a step that needs an owner.

## From this file to tables

The model is deliberately not a schema, but it decides one:

| In the model | Becomes, later |
|---|---|
| grain sentence | the primary key of the table |
| stable key | the join column; labels become display columns |
| kind = versioned | a row per version with validity dates; consumers pick "as of" |
| kind = overlay | a table the application owns, with a retirement rule |
| writer | the schema or database the table lives in, and who may be granted writes |
| a term with two formulas | two columns with two names, never one |
| an *Unknowns* row | a nullable column plus a written rule for the display; or a named member in a key column |
| an OPEN decision | a column or table that must not be built yet |

Declaring the grain before choosing attributes and measures is the oldest rule
of dimensional design; mixing two grains in one table is how totals double.

## Mapping to formal vocabularies

Only when the user asks for a formal artifact. The conceptual model stays the
source; the export is generated from it.

| This file | SKOS | OWL | SHACL | Data contract |
|---|---|---|---|---|
| glossary term | concept with preferred label, alternative labels, definition | - | - | business term on a property |
| entity | - | class | node shape | schema object |
| relationship | - | object property | property shape | relationship or reference |
| rule in words | - | axiom, where expressible | constraint | quality rule |
| owner, status | note or custom property | annotation | - | team, roles |

Two cautions. OWL reasons under an open-world assumption - a fact that is absent
is unknown, not false - so "every booking has a guest" is not something OWL will
flag when the guest is missing; validating that a required value is present is
what a shapes language is for. And a model that validates is not thereby right:
the definitions still need their owners' agreement.

## Sources

- Declare the grain before dimensions and facts; do not mix grains in one table:
  Kimball Group, "Four-Step Dimensional Design Process" and "Grain" -
  <https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/four-4-step-design-process/>,
  <https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/grain/>
- Transaction, periodic snapshot and accumulating snapshot fact tables:
  <https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/periodic-snapshot-fact-table/>,
  <https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/accumulating-snapshot-fact-table/>
- Overwriting an attribute loses its history; adding a dated row keeps it:
  <https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/type-1/>,
  <https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/type-2/>
- Ratios are not additive; keep the components and divide after summing:
  <https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/additive-semi-additive-non-additive-fact/>
- Competency questions as the scope test of an ontology: Noy and McGuinness,
  "Ontology Development 101" (crediting Gruninger and Fox, 1995) -
  <https://protege.stanford.edu/publications/ontology_development/ontology101.pdf>
- OWL 2 and the open-world assumption: <https://www.w3.org/TR/owl2-primer/>;
  SKOS: <https://www.w3.org/TR/skos-reference/>; SHACL: <https://www.w3.org/TR/shacl/>
- Open Data Contract Standard (Bitol):
  <https://github.com/bitol-io/open-data-contract-standard>
