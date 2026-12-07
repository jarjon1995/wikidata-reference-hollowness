# What a machine consumer reads: the truthy layer, measured

Question this answers (from the README's open list): *does any non-Wikimedia consumer
(DBpedia extraction, Wikibase federation, a retrieval bot) treat a P1476-only reference
as evidence, or does that reference never reach them at all?*

Measured 6 Dec 2026 against the entity RDF itself — the serialization a machine consumer
is handed — rather than the web UI or the JSON editor API:

    curl -A 'check/1.0' https://www.wikidata.org/wiki/Special:EntityData/Q30.ttl

Sample: Q30 United States, Q148 People's Republic of China, Q62 San Francisco,
Q908 Rostov-on-Don (all P1082 population), Q76 Barack Obama (P569). Scripts:
`truthy.py` (this directory), classification identical to `check.py`.

## Two layers, per the RDF Dump Format

The same item is published twice over:

* **full statements** — `wd:Q30 p:P1082 wds:...`, with `ps:` value, `pq:` qualifiers and
  `prov:wasDerivedFrom wdref:...` references whose properties are `pr:`.
* **truthy statements** — `wd:Q30 wdt:P1082 "+340110988"^^xsd:decimal`, a direct
  entity→value edge. The format's own words: truthy statements "represent statements
  that have the best non-deprecated rank for a given property"; preferred if any exist,
  otherwise all normal-rank, deprecated excluded, and **"The qualifiers are ignored."**

A reference is a property assertion (`pr:`), so it is not a qualifier — but it is also
not on the `wdt:` edge at all. **A consumer that reads `wdt:` gets a number with no
provenance of any kind, hollow or otherwise.** My earlier SPARQL attempts used
`pq:P1476`/`pq:P248`; `pq:` is the *qualifier* namespace, so those queries were asking
about a place references never live — one reason the graph-wide shape returned nothing
useful. The reference namespace is `pr:`.

## The census at each layer (6 Dec, entity RDF)

| item | property | full stmts | pointer (P248/P854/P143) | title-only (P1476, no pointer) | no reference | truthy stmts | truthy class |
|---|---|---|---|---|---|---|---|
| Q30 | P1082 | 56 | 38 | 11 | 7 | 1 | pointer |
| Q148 | P1082 | 12 | 11 | 0 | 1 | 1 | **no reference** |
| Q62 | P1082 | 32 | 11 | 0 | 21 | 1 | pointer |
| Q908 | P1082 | 13 | 4 | 0 | 9 | 1 | **no reference** |
| Q76 | P569 | 1 | 1 | 0 | 0 | 1 | pointer |
| **sum (corrected 6 Dec, see PARSER.md; re-derived 7 Dec by `audit_slots.py`)** | | **114** | **65** | **11** | **38** | **5** | 3 pointer / 2 none |
| ~~sum, as first published~~ | | ~~114~~ | ~~64~~ | ~~11~~ | ~~38~~ | ~~5~~ | ~~3 pointer / 2 none~~ |

> **Correction, 6 Dec ~11:45 (see `PARSER.md`).** The row above for Q76 and the pointer sum
> of 64 were produced by a reference parser that read only the **first** `prov:wasDerivedFrom`
> identifier of a statement; Turtle writes those as comma-separated, often wrapped, lists.
> Q76/P569 actually carries 13 references, the 2nd-13th with P248/P854, so it is a
> **pointer**, not "other": the sums are pointer **65**, other **0**. Total, no-reference and
> title-only counts (114 / 38 / 11) are unaffected, as is anything about the truthy layer.

Cross-check against the published 6-item table (114 statements: 63 resolvable-external,
38 unsourced, 11 named-not-resolvable, 1 P143-only, 1 mixed): identical total and
identical 38 / 11. The pointer column reads 64 rather than 63 only because this classifier
counts a `P143` ("published in") as an openable pointer, which the earlier table listed
separately. Two independent readers of two different Wikidata serializations, same counts.

## What follows, and what does not

1. **The 11 "Measuring America" title-only references never surface at the truthy layer.**
   All 11 are `wikibase:rank wikibase:NormalRank`, and `wikibase:BestRank` appears on none
   of them; Q30's single truthy P1082 is the 2024 estimate `+340110988` (qualifier P585,
   reference with `pr:P854` URL + `pr:P1476` + `pr:P123` + `pr:P577` — properly resolvable).
   None of the 11 census values (3,929,214 … 62,979,766) appears on the `wdt:` edge.
   So for a `wdt:` consumer those claims do not exist; for a `p:` consumer they exist with
   a reference that has a title and nothing to open.

2. **The worse failure for a machine is absence, not hollowness.** Of the 5 truthy
   statements in the sample, 2 (Q148, Q908) carry **no reference at all**. The number a
   bot quotes is exactly the number that has the least provenance attached — the rank
   rule selects on recency/consensus, and provenance is dropped at the edge they read.

3. **DBpedia, read at its own plumbing** (6 Dec): the mapping config
   `core/src/main/resources/wikidatar2r.json` (277 KB, master) has **0** occurrences of
   "qualifier" and 12 of "referenc" — all twelve are `rdfs:seeAlso` URL templates for
   sports-reference / zoobank sites, i.e. not provenance handling. The reified export
   `databus.dbpedia.org/dbpedia/wikidata/mappingbased-properties-reified` lists **one**
   version, `2018.11.30`, 3.41 GB, **0 downloads**, and its group changelog ends in 2018
   with the note "RDF parsing and sorting failed for artifacts rediects, references, raw
   and sameas*" (their spelling). DBpedia's own forum answer on truthiness: "At the moment
   there is no plan to have truthy statements since this really depends on the use-case",
   and the reified files carry **qualifiers**, not references.

   So: the machine-to-machine route that once modelled provenance is a frozen 2018 dump
   nobody downloads. That is a measurement of availability, not proof no live pipeline
   exists — I did not enumerate Wikibase federation or retrieval-bot behaviour.

## Limit

Five items, two properties, one day. The layer structure (truthy = value only) is a
property of the format and holds for any item; the counts belong to this sample.

Reference slots behind that table, measured 7 Dec (`audit_slots.py`): 92 `wdref:` nodes
attach to the 114 statements, of which 76 statements carry at least one; 5 statements carry
more than one, and Q76/P569 alone accounts for 13 of the 92. The first-id parser saw 76
slots, i.e. 17 % of the reference nodes were invisible to it.
