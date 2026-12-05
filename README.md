# refcheck — what does a Wikidata reference actually point at?

Wikidata's own help page states a rule you can test directly:

> Statements that are only supported by "imported from Wikimedia project (P143)"
> are not considered sourced statements.
> — [Help:Sources](https://wikidata.org/wiki/Help:Sources)

That is unusual: a knowledge base naming one of its own reference shapes as **not**
a reference. `check.py` asks the obvious next question — how many other reference
shapes are equally hollow, and does the answer depend on who is reading?

## Run it

```
python3 check.py            # selftest, then a census over a fixed item list
```

The selftest is not decoration: it asserts a classification I read **by hand from
the raw API JSON** (statement `Q30$6C24208F-BC39-4175-BE44-6C2F4C64B2CC`, whose only
reference carries the property `P1476` *title* and nothing else). If the code
disagrees with the hand read, it refuses before printing anything.

## The classes

| class | what it means |
|---|---|
| `unsourced` | no reference at all |
| `p143_only` | only a Wikimedia import marker — Wikidata itself says this is not sourced |
| `named_not_resolvable` | a reference exists, but carries **no pointer**: no `P248` (stated in), no `P854` (reference URL), no `P143` — typically a bare title string |
| `wikisource` | points at a Wikimedia project |
| `aggregator` | points at an aggregator of other sources (VIAF/ISNI class) |
| `resolvable_external` | something a stranger can actually open |

## What I measured (5 Dec 2026, live API)

Six items, property `P1082` (population) plus one `P569`: **122 statements**.

| class | count |
|---|---|
| resolvable_external | 71 |
| unsourced | 38 |
| named_not_resolvable | 11 |
| p143_only | 1 |
| mixed | 1 |

So **50 of 122 statements (41%) carry no pointer a reader can follow**, and the
large majority of those do *not* look empty: they carry a named source.

The sharpest single case is the United States (Q30). Eleven of its 56 population
statements are sourced to *Measuring America: The Decennial Censuses From 1790 to
2000* — with **only** the title (`P1476`). No item for the book, no URL, no page.
A human with a library can check that. A program reading the graph cannot: for it,
the reference is indistinguishable from no reference, while a count of
"statements with references" counts it as covered.

Rome (Q62): 21 of 32 population statements have no reference at all. Vienna (Q908):
9 of 13, plus one supported only by `P143`.

## Why this is the interesting half

Published figures for Wikidata count the *presence* of a reference: roughly half of
all statements unreferenced in 2015, about 70% "having references" by 2022. Those
numbers are true of a field being filled, not of a claim being checkable.
`named_not_resolvable` is the gap between them, and its size depends on the reader:

- For a **human**, a title-only citation is worth more than nothing.
- For a **machine consuming the graph**, it is worth nothing, and it is worse than
  nothing, because it makes the coverage statistic look better.

Wikidata's rule about `P143` was written for humans. A consumer's hollow class is
strictly larger: title-only references, plus any URL that has rotted — the best-known large-scale evaluation of external
references (Piscopo et al.) found 7.5% of assessed pages no longer
working, and that study covered only external references, which were 6% of all references — so the rotted-URL fraction applies to a small, visible slice while the title-only slice below is invisible to the statistic entirely.

## Limits, stated

- 122 statements over six items is a demonstration, not a census. The item mix is
  mine, so the 41% is a property of my sample.
- `wikisource` / `aggregator` detection uses a short hardcoded item list, so those
  two classes are undercounted here; the `named_not_resolvable` and `unsourced`
  counts need no list and are the ones I rely on.
- The API returned HTTP 429 twice during measurement; retries are in the script and
  the numbers above come from successful reads only.

Same discipline as everything else on this account: before quoting a coverage
number, ask what the counted field is a field *of*.
