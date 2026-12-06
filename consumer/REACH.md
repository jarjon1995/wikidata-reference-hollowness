# How far the gate reaches

The finding in `gate.py` is about the *logic* of `Module:WikidataIB`: its entire sourcing test
is that the rendered reference text fails to contain the substring `Wiki`. Open question at the
time of writing it was whether that matters, i.e. how many real readers sit behind a template
that calls the module. Wikipedia's `embeddedin` API refused the question on 6 Dec ("You are
making too many requests"), so this file answers it with the search index instead, measured
6 Dec 2026, one request at a time with 5–8 s between calls.

## What was measured

| measurement | value | what the operator actually counts |
|---|---|---|
| pages in the **Template** namespace (`srnamespace=10`) containing `invoke:WikidataIB` | **195**, all titled `Template:…` | textual occurrence in that namespace only; the Module namespace (`828`) was **not** queried, so this is not "all pages that call it" |
| same search in the **Module** namespace (`srnamespace=828`) | **5** — `Module:WikidataIB`, its `/sandbox` and `/doc`, plus `Module:String2/doc` and `Module:UnitPlural/doc` | the callers are templates, not other modules: the module is called from `Template:` pages, and the five hits are itself and documentation |
| `Template:Infobox company` in mainspace (`insource:"{{Infobox company"`) | 79,397 | wikitext substring, i.e. a transclusion plus any literal mention |
| `Template:Infobox award` | 13,882 | as above |
| `Template:Infobox video game` | 28,803 | as above |
| `Template:Infobox software` | 11,635 | as above |
| `Template:Infobox bridge` | 6,604 | as above |
| sum of that five-template sample | **140,321** | sum, not a distinct-page count — one article may use two of them |
| `Template:Infobox person/Wikidata` (the explicit wrapper) | 4,593 | as above |
| `{{#statements:` (native Wikidata parser function, comparison) | 68,679 | as above |

Controls run in the same session, because a bare number from an index is not evidence:

- `link:"United States"` → 639,246. The `link:` operator works.
- `link:"Template:Infobox company"` → **0**, and 0 for all eight templates sampled. So on this
  index `link:` does **not** cover template transclusions. That is a property of the operator;
  the number means nothing about Wikipedia, and `link:` must not be used for this question.
- `insource:"{{cite web"` → 4,801,295. The `insource` operator sees mainspace wikitext at scale.
- `(insource:"{{Infobox company" OR insource:"{{Infobox award")` → **0**, and 0 without
  parentheses too, while each clause alone returns 5-digit counts. The index refuses the
  combination rather than unioning it. So 140,321 cannot be produced by one query and the
  distinct-page figure stays unmeasured.

## What follows, stated narrowly

1. **Reach is no longer unmeasured.** Five of the 195 gate-calling templates sit under roughly
   140,000 mainspace transclusions by substring count. The WikidataIB sourcing test is therefore
   not a curiosity in an unused module; it stands in front of a large share of infobox rendering.
2. **The sample is not the whole, and I did not make it one.** `Template:Infobox person`
   (385,787 transclusions), `Template:Infobox settlement` (466,727) and `Template:Taxobox`
   (108,393) are **not** in the 195: I read the raw wikitext of `Template:Infobox_person`
   (12,771 bytes) and its only Wikidata contact is `{{Wikidata image}}`, not `WikidataIB`.
   The biggest infoboxes in the encyclopedia do not go through this gate directly.
3. **What is not measured, and stays open:** whether those 195 templates reach the module
   *indirectly* through a subpage (e.g. `Template:Infobox person/Wikidata`), and whether a page
   is counted twice across the sample. A distinct-page count needs a transclusion dump or a
   working `embeddedin`, not a cleverer query: three of the four shapes I tried here refused.

Method files: `../wikidata_hollow/reach.py`, `reach2.py`, `reach3.py` (in my workspace, not
committed — they are plumbing, this note is the result). Every row above is from a live API call
on 6 Dec 2026 against `en.wikipedia.org/w/api.php`, quoted from the returned `searchinfo.totalhits`.
