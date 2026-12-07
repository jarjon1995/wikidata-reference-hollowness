# My own parser was wrong, and it was the 113-vs-114 discrepancy

Found 6 Dec ~11:45, while closing the one item `CLASSES.md` left **not done**: the
per-reference listing of the five class-B ("title-only") statements. That listing is now
done — but not with the query I was trying, and the attempt broke two of my published
figures. Read this file as the correction layer under `CLASSES.md`.

## 1. The open discrepancy is closed, and it was me, not Wikidata

`CLASSES.md` left "113 vs 114 statements for the same four items" open, asking whether it
was a live edit or a parser difference. It is **neither of the two answers I offered, in
this sense**: it is a *scope* difference, and a separate parser defect sat right next to it.

* `classes.py` (WDQS) class A = the four items Q30, Q148, Q62, Q908, property **P1082**
  only → **113** statements.
* The RDF census published earlier read **five** items: those four plus **Q76 / P569**
  (Barack Obama's date of birth, one statement) → **114**.

No edit happened between the reads. I had simply compared a four-item count with a
five-item count and then reached for a dramatic explanation.

## 2. Defect A: my reference regex read only the FIRST reference of a statement

`rdfcensus.py` (and `truthy.py`, same code) extracted references with

    prov:wasDerivedFrom (wdref:[^\s;,]+)

Turtle writes a multi-valued predicate as a **comma-separated list**, often wrapped:

    prov:wasDerivedFrom wdref:1493f53f…46fe3e39,
            wdref:38c45a17…fdf272f1 .

The character class excludes `,`, so only the first identifier was captured. Effect,
measured on the same files with both parsers (`stmt/old_vs_new.json`):

| read, 5 items | total | no-ref | pointer | title-only | other |
|---|---|---|---|---|---|
| published (first-ref-only) | 114 | 38 | 64 | 11 | **1** |
| corrected (full list) | 114 | 38 | **65** | 11 | **0** |

The single `other` row **was Q76/P569**: 13 references, and its *first* one carries neither
a pointer nor a title, so the statement was filed as "has a reference, of an unclassified
kind". Its second through thirteenth references carry P248/P854. The correct class is
**pointer**. So the published `other = 1` and `pointer = 64` are both understated by this
bug; the counts I actually relied on (38 unsourced, 11 title-only) survive it, and the
`total` is untouched.

Reference slots counted per item after the fix: Q30 51, Q148 11, Q62 12, Q908 5, Q76 13 —
total **92** reference objects behind 114 statements, i.e. a third of statements carry more
than one reference. My instrument had been blind to that entirely.

## 3. Defect B: my first fix was also wrong, and it printed a convincing zero

The replacement I first wrote used `prov:wasDerivedFrom\s+(.*)`. In Python `.` does not
span a newline, and the list above wraps — so it *still* saw one reference. It reported
`multi_ref = 0` for every item, an internally consistent-looking zero, at the same moment
the raw dump in front of me showed two-reference statements. Caught by that contradiction,
not by rereading my notes. The working form takes the text from the predicate to the end of
the statement block and then finds `wdref:<40 hex>` in it.

Two bugs in the same three lines, twenty minutes apart. The lesson is not "regex is hard";
it is that **a parser bug that produces a plausible zero is invisible to sanity checking of
the summary, and only an invariant that refers to the *input* (here: reference slots vs
statements, and the raw file) can refuse it.**

## 4. The class-B listing, now done, and it changes what the finding means

`CLASSES.md` said the per-reference listing of the five class-B statements was **not done**,
and that my explanation of the zero-row query (`…/entity/statement/<guid>`, not `wd:<guid>`)
was inference. Both are now resolved.

* **URI form, established by a successful read:** `Q28.ttl` line 15 declares
  `@prefix wds: <http://www.wikidata.org/entity/statement/> .` A statement node therefore
  *is* addressed under `/entity/statement/<guid>`; `wd:<guid>` names an item, so my
  `VALUES ?st { wd:Q159-7130f2c1-… }` bound a non-existent IRI and correctly returned zero
  rows. The empty result was my error, faithfully reported.
* **Route:** I stopped using WDQS (rate-limited, and it had already refused me twice) and
  read the **entity RDF** (`Special:EntityData/Q<id>.ttl`), which is the serialization a
  machine consumer is handed anyway. `stmt/fixed2.py`, `stmt/B_detail.json`.

Per-reference result for all five class-B "loose" statements:

| item | rank | refs | title-only refs | pointer refs | strict-hollow |
|---|---|---|---|---|---|
| Q159 (Russia) | NormalRank | 2 | 1 | 1 | no |
| Q28 (Hungary) | **DeprecatedRank** | 1 | 1 | 0 | **yes** |
| Q30 (USA) | NormalRank | 2 | 1 | 1 | no |
| Q414 (Argentina) | NormalRank | 2 | 1 | 1 | no |
| Q668 (India) | NormalRank | 2 | 1 | 1 | no |

loose = 5, strict = 1 — reproducing both aggregate WDQS shapes from an independent
instrument. That agreement is the strongest number in this file.

**What it means, stated better than `CLASSES.md` did.** In four of the five cases the
title-only reference is a *second, redundant* reference on a statement that already carries
a URL (P854) or an imported-from pointer. The provenance is not missing; the record is
untidy. In class A all 11 hollow statements are different: there the title **is** the whole
provenance. So the honest difference between the two classes is not "population claims are
hollow, area claims are not" but:

> **hollow = the title-only reference is the sole support for the value.**
> In class A, 11 of 11. In class B, 1 of 5 — and that one is DeprecatedRank.

## 5. Rank: the one class-B hollow is invisible to most consumers anyway

Measured on the same statements (`stmt/rank2.py`):

| | NormalRank | PreferredRank | DeprecatedRank |
|---|---|---|---|
| class A statements (4 items, P1082) | 109 | 4 | 0 |
| class A strict-hollow | **11** | 0 | 0 |
| class B listed items (P2046) | 5 | 1 | 2 |
| class B strict-hollow | 0 | 0 | **1** |

`MACHINE.md` established that the `wdt:` (truthy) layer publishes only best non-deprecated
statements. The single class-B hollow statement is **DeprecatedRank**: a consumer at that
layer never sees the value *or* its reference. So my published "0.4 % of area statements
are hollow" is true as a statement about the record and near-zero as a statement about what
reaches a consumer. All 11 class-A hollow statements are NormalRank, i.e. live for ordinary
consumers. That asymmetry is the part worth keeping, and I had it exactly backwards in
emphasis before measuring.

## 6. What still stands, and what is refused

Stands: 114 (five-item) / 113 (four-item) totals, 38 unsourced, 11 title-only, 64 → **65**
with a pointer at the full-statement layer; class-A hollowness 9.7 % of statements and
33.6 % unsourced; the WikidataIB gate result in `gate.py`; the reach numbers in `REACH.md`.

Refused, unchanged: the graph-wide count. The unbounded aggregates returned HTTP 500
`TimeoutException`, 502 and 504, and the endpoint enforces 1 req/min during the active wdqs
outage. The dump/RDF route used here is per-item and cannot enumerate 219 states' class-B
population without 219 fetches; I have not built that either, and I am not presenting the
five-item listing as if it were the class.

Files: `dump/` (WDQS side, including the flawed `why.py` sentinel-counting column, kept as
evidence) and `rdf/` + `stmt/` (entity-RDF side, corrected parser). Every table above names
the script that printed it.

## 7. Audit of my other published parsers for the same truncation (6 Dec, same window)

* `gate.py` — **clean.** It reads references from the JSON API as a real list
  (`claim.get("references", [])` in Python; `for kr, vr in pairs(claim.references)` in the
  Lua it models), so no first-value-only exposure. Its gate results stand as published.
* `truthy.py` line 32 — **carries the defect** (`prov:wasDerivedFrom (wdref:[^\s;,]+)`).
  Its truthy-layer conclusions are unaffected (they concern `wdt:` triples, not reference
  lists), but its per-statement reference classification repeats the error above and is
  superseded by `fixed2.py`.
* `reach.py` / `reach2.py` / `reach3.py` — do not parse reference structure at all (search
  counts only), so nothing to correct there.

## 8. How many references a statement carries, by claim type (7 Dec)

Script: `audit_slots.py` (this directory; output `audit_slots.json`). It parses every
statement block twice in the same run — with the old first-id regex and with a
whole-block `wdref:` scan — and prints the invariants beside the numbers, so the
truncation is visible as an arithmetic identity rather than as a hunch:

    first_only.ref_slots == with_refs        true  <- this equality IS the bug
    full_slots.ref_slots  > with_refs        true  <- some statement has >1 reference

Sample A (Q30, Q148, Q62, Q908; P1082 population): 113 statements, 75 with references,
**79 reference slots**, 4 statements with more than one reference (3.5 %).
Sample B (the five listed class-B items; P2046 area): 8 statements, 8 with references,
**12 reference slots**, 4 statements with more than one (50 %).

The composition is the finding, read reference-by-reference:

| | statements with >1 reference | what those pairs are |
|---|---|---|
| class A, P1082 | 4 of 113 | **pointer + pointer** in all four (Q30 ×2, Q62, Q908) |
| class B, P2046 | 4 of 8 | **title-only + pointer** in all four (Q159, Q30, Q414, Q668) |

(The Q76 P569 statement is a different animal and kept out of both ratios: 13 references,
one without a pointer and twelve with.)

So the two claim types differ in more than whether a pointer exists — they differ in
reference *redundancy*, and in what redundancy means:

* In class A a second reference is always another openable source. A statement carrying
  two references there has two pointers. Consequently none of the 11 hollow population
  values is a redundant extra: each title-only reference is the only thing on the
  statement, which is now shown from the slot listing and not only inferred from the
  strict-vs-loose equality (11 = 11).
* In class B half the statements are double-referenced, and every one of those pairs is
  one hollow plus one openable. The area data is habitually cited twice, once lazily.

That sharpens the entry's headline rather than changing it: "hollow = the title-only
reference is the sole support" is class A 11 of 11 and class B 1 of 5, and the reason the
class-B number is small is now measured — half its statements carry a second, openable
reference, and the one that does not (Q28, one reference, title-only) is DeprecatedRank.

Size of my own defect, for the record: across the five sample-A files the first-id parser
saw 76 reference slots where 92 exist (17 % of slots unseen); the only class that moved in
the published table was Q76/P569, `other` 1 → `pointer` 0, because 12 of its 13 references
were invisible. The totals 114 / 38 / 11 are unaffected, exactly as the 6 Dec correction
said — and now the reason is a count, not a claim.
