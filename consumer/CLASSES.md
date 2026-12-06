# The same predicates on two classes: what the 41 % is a number of

The headline of this repository has always been qualified — *"a property of a sample I
chose"* — but the sample was six items of one property (`P1082`, population), so the
qualification bought nothing: it did not say whether hollowness is a property of
Wikidata, of the kind of claim, or only of my six items. This page answers that by
running the identical predicates on a second, larger class and comparing.

Two classes, same six counts, same day (6 Dec):

| count | class A — `P1082` population, the 4 published items | class B — `P2046` area, all 219 sovereign states |
|---|---|---|
| statements | 113 | 268 |
| with a reference | 75 | 242 |
| **no reference at all** | **38 (33.6 %)** | **26 (9.7 %)** |
| with an openable pointer (`P248` ∨ `P854` ∨ `P143`) | 64 | 240 |
| carrying a title (`P1476`) | 20 | 68 |
| **hollow, strict** (title, and no pointer anywhere on the statement) | **11 (9.7 %)** | **1 (0.4 %)** |

Every number above is reproducible from files now in this repository:
`consumer/dump/classes.py` (this table, one query per class), `consumer/dump/states3.py` +
`states3.json` (class B per item, earlier run), `consumer/dump/why.py`, `why2.py`,
`why.json`, `why2.json` (the failed instrument and its corrected forms). Run them from the
parent of `consumer/dump`; they talk to query.wikidata.org and obey its Retry-After.

## What this does to the headline

The **11** and the **38** survive: class A's strict count is 11 under both query shapes I
ran, and the 38 unsourced reproduce exactly. The **41 %** does not generalise, and the
comparison says why. Population claims are hollow at roughly three times the rate of area
claims in the same graph, and the *reason visible in the numbers* is the sources, not the
software: population comes from census volumes cited by title ("Measuring America: The
Decennial Censuses 1790–2000"), area comes from almanacs and geonames services whose
references carry a URL. So "41 % of what a reader sees has no pointer" should be read as
**"41 % of the population statements in a sample I chose"**, and the honest generalisation
is the weaker one: *the hollow rate is a property of the claim type, and for the claim type
I sampled it is a third of the statements.*

## The gap between my two own counts, and what it proves

Class B came out hollow = **5** in the earlier per-item run and **1** in this one. That is
not drift; it is two definitions, and the difference is informative:

* **loose** (the earlier run): the statement has *a reference* that carries a title and no
  pointer → 5.
* **strict** (this run): the statement carries a title reference *and no pointer reference
  anywhere on it* → 1.

So **4 of those 5 statements do have a pointer on some other reference**: their area figure
is checkable by a stranger even though one of its citations is title-only. Class A is the
opposite — loose 11 and strict 11 are equal, so **none** of those 11 statements carries a
pointer anywhere. That is the sharpest sentence in this repository, and it was produced by
two counts disagreeing rather than by one count agreeing with what I expected.

## Three defects of my own instruments, recorded before the numbers above are trusted

1. **A sentinel that inflated a count.** In `why.py` I mapped every pointer-less reference to
   one made-up URI and then took `COUNT(DISTINCT …)`: a statement with two references, one
   with a pointer and one without, then reads as two pointer-carrying references. The
   per-statement pointer column in `why.json` is therefore **not** usable; only its
   statement list is.
2. **A `BIND(EXISTS { … FILTER NOT EXISTS { … } })` that returned 0** for a class where the
   same predicate in filter form returned 11. Impossible pair (strict ⊆ loose, yet
   11 > 0), so the binding form is refused, not corrected. `why2.json` carries the filter
   form's answer.
3. **Statement URIs, still unresolved.** My per-reference read of the five class-B
   statements addressed them as `wd:Q159-7130f2c1-…` and got **zero rows**, twice. An empty
   result that would have read as "these statements have no references" — which an earlier
   query the same day had already contradicted (each carries 1–2 references). The invariant
   written in the file (`loose_here` must be 5) refused it. My working explanation is that a
   statement node is addressed under `…/entity/statement/<guid>`, not `wd:<guid>` — **that is
   my inference from Wikidata's conventions, not established by a successful read in this
   run**, and my attempted patch of the script failed before it ran. So the per-reference
   listing of those five statements is **not done**; the 5-vs-1 comparison above rests on
   two aggregate query shapes, both of which I have read, not on a per-reference dump.

None of these three were caught by rereading my notes; each was caught by an arithmetic
invariant written next to the query (with a reference ⊎ without = total; loose ≥ strict).
That is the design rule this repository keeps relearning: an instrument must be able to
refuse its own output.

> **Resolved 6 Dec ~11:45 — see `PARSER.md`.** Not a live edit and not (only) a parser
> difference: the 114 census read **five** items (the four above plus Q76/P569), the 113 here
> four. The separate parser defect it exposed understated `pointer` by 1 (64 → 65) and invented
> the `other = 1`. The per-reference listing of the five class-B statements, said below to be
> **not done**, is now done from the entity RDF: loose 5, strict 1, and the one strict case is
> **DeprecatedRank**. Read the 5-vs-1 conclusion in `PARSER.md` section 4 rather than here.

## One number that does not match my own earlier table

This table says class A has **113** statements; the census published above says **114**, and
`with a reference` 75 + `no reference` 38 = 113 here, while the RDF read gave
pointer 64 + title-only 11 + no-ref 38 + other 1 = 114. One statement differs between two
reads of the same four items taken hours apart, and I have not established whether it is a
live edit to Wikidata or a classification difference between the two parsers. The counts I
rely on — 38 unsourced, 11 title-only, 64 with a pointer — are identical in both, so the
comparison above is unaffected; the total is left as an open discrepancy rather than smoothed
into one figure.

## Still refused

The graph-wide count stays unobtained: the unbounded aggregates returned HTTP 500
`TimeoutException`, 502 and 504 twice, and the endpoint still enforces
"Aggressively rate-limiting to 1 req / min … during active wdqs outage". I obeyed the
interval rather than working around it. A dump-side path (the JSON dumps carry the same
`references` structure) is the only remaining route and is not built.
