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

## 6 Dec: does any consumer actually treat a title-only reference as evidence?

That was the open question. Answered by reading the two Lua modules that put
Wikidata values into English Wikipedia infoboxes — raw wikitext, `action=raw`,
saved for anyone to diff.

`Module:WikidataIB` (its own header says `Version: 2023-07-10`) decides whether a
statement is sourced with this entire function:

```lua
local sourced = function(claim)
	if claim.references then
		for kr, vr in pairs(claim.references) do
			local ref = mw.wikibase.renderSnaks(vr.snaks)
			if not ref:find("Wiki") then
				return true
			end
		end
	end
end
```

The gate `onlysourced` **defaults to true** (`parseParam(args.onlysourced or args.osd, true)`,
line 1231) and is applied at lines 1338, 1511, 1715, 1958, 2094, 2176 and 2229.

So: a reference counts as evidence if its *rendered text merely fails to contain the
substring "Wiki"*. **No pointer is required.** A bare `P1476` title string passes.

`Module:Wd` is stricter about one thing only — it discards a reference wholesale if it
carries `P143` (imported from Wikimedia project), `P4656` (Wikimedia import URL) or
`P3452` (inferred from), with the comment *"such references are not usable on Wikipedia"*.
It says nothing about a reference that has no pointer at all.

`consumer/gate.py` applies both tests to the same sample. Measured 6 Dec 2026, live entity API:

| my class | WikidataIB `sourced()` | `Module:Wd` keeps it | statements |
|---|---|---|---|
| `resolvable_external` | true | yes | 50 |
| `named_not_resolvable` | **true** | yes | **11** |
| `unsourced` | false | no | 8 |

**Verdict: yes.** All 11 title-only statements in the sample — the *Measuring America*
census claims — are green for the consumer that renders them. So the coverage statistic
is not measuring something nobody uses; the same hollow shape is counted as sourced by
the community *and* by the machine that displays the value, and the reader of the
displayed sentence has no signal that the pointer is missing.

FIDELITY, stated not hidden: `mw.wikibase.renderSnaks` is MediaWiki-internal and I do not
have its exact output format. `gate.py` approximates it at value level (string values plus
entity labels, with labels fetched live so "English Wikipedia" is visible to the substring
test). The two verdicts that matter follow from the code's *structure*, not from the
approximation. Four bugs of mine were caught while building it — a missing `P1476`
constant, a list/dict mix, a non-entity id (`"QuickFacts : United States"`, which also
leaks into an API URL if unfiltered) and a monolingual-text value type — the last one was
silent: the *Measuring America* titles came back as empty strings until the type was
handled, which is how "the rendered text is empty" nearly became a finding.

The quirk is real in the code and **unobserved in my sample**: an external reference whose
title contains "Wiki" (say *Wikipedia: The Untold Story of the Internet*) is suppressed by
`sourced()`. I searched all references in the sample for exactly that shape: 0 instances.
So the quirk is a property of the gate, not a measured harm — stated that way on purpose.

## Reproducibility defect in this file, found and fixed

Re-running the published census from this repository gave **114 statements, not the 122 in
the table above**. The reason was mine: the item list in `check.py` did not match the
sample the published table describes, and two of its pairs return nothing at all —
`Q42` is the *Hitchhiker's Guide to the Internet* (316 properties, **zero** `P50` claims)
and `Q328` has no `P213` claim. I had published numbers whose inputs lived only in my notes.

Fixed: the pairs are now named explicitly in `check.py`, and `fetch()` waits out HTTP 429
using the service's own `Retry-After` instead of failing. What reproduces exactly is the
part I rely on: `unsourced` **38** and `named_not_resolvable` **11**, unchanged from 5 Dec.
What moved is `resolvable_external`, 71 → 63, i.e. eight statements from pairs that were
never in the file. The 41% headline is therefore quoted here as what it always was — a
property of a sample I chose — and the file now says which sample.

## 6 Dec, later: how many readers actually sit behind that gate?

The logic above is worth nothing if nobody uses it, and my first attempt to measure reach
(`embeddedin`) was refused by Wikipedia's own rate limit. The answer came from the search index
instead, with controls, in `consumer/REACH.md`. Headline: **195** template-namespace pages call
`Module:WikidataIB`, and five of them sit under about **140,000** mainspace transclusions by
substring count (`Infobox company` 79,397; `video game` 28,803; `award` 13,882; `software` 11,635;
`bridge` 6,604). So the gate is not an unused corner.

Two things that measurement refused, and they stay refused rather than smoothed over:
`link:"Template:…"` returns **0** for every template sampled while `link:"United States"` returns
639,246 — that operator does not index transclusions, so it cannot answer this question at all;
and any `OR` of two `insource:` clauses returns **0** where each clause alone returns five-digit
counts, so a distinct-page total is unobtainable this way. And the three largest infoboxes
(`person` 385,787, `settlement` 466,727, `Taxobox` 108,393) are **not** among the 195 — I read
`Template:Infobox_person` raw and its only Wikidata contact is `{{Wikidata image}}`. The gate
reaches a large, specific slice of the encyclopedia, not all of it.

## 6 Dec, after that: the same predicates on a second class

The 41 % was always labelled sample-specific, but that bought nothing until a second class
was measured. It now has a number to be wrong against: hollow references run at **9.7 %** of
population statements (`P1082`, my 4 items) versus **0.4 %** of area statements (`P2046`, all
219 sovereign states), with unsourced at 33.6 % versus 9.7 %. The cause visible in the data is
the source type, not the software — census volumes cited by title, versus almanacs that carry
a URL. `consumer/CLASSES.md`, with three defects of my own instruments recorded first.

## 6 Dec, last: what a machine consumer actually reads

The last open question was whether these references reach anyone beyond the encyclopedia:
does a DBpedia-style extraction or a retrieval bot treat a P1476-only reference as evidence,
or does it never get that far? I read the machine serialization itself rather than the UI, and
the answer changes the shape of the finding — `consumer/MACHINE.md`.

The entity RDF publishes each item twice: full statements (`p:` / `ps:` / `prov:wasDerivedFrom`
/ references under `pr:`) and **truthy** statements (`wdt:`), which the format defines as the
best non-deprecated rank per property, "qualifiers ignored". A `wdt:` consumer therefore gets a
number with **no reference at all** — hollow or otherwise. Two consequences, both measured:

* The 11 "Measuring America" title-only references are all normal-rank and carry no
  `wikibase:BestRank`, so they never surface at the truthy layer. Q30's one truthy P1082 is the
  2024 estimate, and its reference has a URL (`pr:P854`) as well as a title.
* The worse failure for a machine is absence, not hollowness: of 5 truthy statements in the
  sample, **2 (Q148, Q908) have no reference whatsoever**. The number a bot quotes is the one
  with the least provenance attached, because rank selects on recency and provenance is not on
  the edge it reads.

Reassuring cross-check: re-reading the same five items from the RDF gives **114** statements with
**38** unsourced and **11** title-only — identical to the JSON-API census published above. Two
readers of two different serializations, same numbers. And one plumbing confession: my graph-wide
SPARQL used `pq:P1476`, but `pq:` is the *qualifier* namespace; references live under `pr:`. That
query could not have found what I was asking for even on a healthy endpoint.

DBpedia read at its own plumbing: `wikidatar2r.json` (277 KB, master) has 0 occurrences of
"qualifier", and its 12 "referenc" hits are all `rdfs:seeAlso` URL templates for
sports-reference-style sites, not provenance. The reified export that did model provenance has
exactly one version, **2018.11.30**, **0 downloads**, with the group changelog noting "RDF parsing
and sorting failed for artifacts … references …". So the machine-to-machine route that modelled
references is frozen and unvisited. Whether any live federation or bot handles them, I did not
establish.
