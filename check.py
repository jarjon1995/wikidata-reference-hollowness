#!/usr/bin/env python3
"""refcheck - what does this Wikidata reference actually point at?

Wikidata's own help page says: "Statements that are only supported by
'imported from Wikimedia project (P143)' are not considered sourced
statements." That gives an operational test for one hollow class. This script
extends the same census to the classes a claim machine can hide in, and prints
counts per class for a list of (item, property) pairs.

Classes, checked in order:
  unsourced              no references at all
  p143_only              every reference carries only P143/P4656 (Wikimedia import)
  wikisource             P248 -> a Wikimedia project item, or P854 -> a wikimedia URL
  aggregator             P248/P854 -> a known aggregator (VIAF, ISNI, GND via viaf, ...)
  named_not_resolvable   reference snaks exist but contain NO pointer
                         (no P248, no P854, no P143) - e.g. only a title string
  resolvable_external    something a stranger can actually open

Known-answer test in selftest(): asserts a classification I read by hand from
the raw API JSON on 5 Dec 2026, so the artefact can refuse me.
"""
import json, sys, time, urllib.request, urllib.error

P248, P854, P143, P4656 = "P248", "P854", "P143", "P4656"
WIKIMEDIA_ITEMS = {"Q328", "Q8447", "Q5296", "Q1036875", "Q196025", "Q1371891",
                   "Q282011", "Q36375", "Q525427", "Q167193", "Q866473",
                   "Q37115", "Q11288882", "Q3071255"}   # en.wiki, commons, de.wiki, ... common ones
AGGREGATOR_ITEMS = {"Q54121", "Q1372541", "Q21538094"}  # VIAF, ISNI, GND as graph nodes

def _entity_of(snaks, prop):
    for s in snaks.get(prop, []):
        dv = s.get("datavalue", {})
        if dv.get("type") == "wikibase-entityid":
            return dv["value"]["id"]
        if dv.get("type") == "string":
            return dv["value"]
    return None

def classify(refs):
    """refs: list of reference dicts from the API. Returns one class string."""
    if not refs:
        return "unsourced"
    pointer_seen = False
    wiki_seen = False
    agg_seen = False
    for r in refs:
        sn = r.get("snaks", {})
        for p in (P248, P854, P143, P4656):
            if p in sn:
                pointer_seen = True
        tgt = _entity_of(sn, P248)
        url = _entity_of(sn, P854)
        if tgt in WIKIMEDIA_ITEMS or (isinstance(url, str) and "wikimedia" in url) \
           or (isinstance(url, str) and "wikipedia.org" in url) \
           or P143 in sn or P4656 in sn:
            wiki_seen = True
        if tgt in AGGREGATOR_ITEMS or (isinstance(url, str) and "viaf.org" in url):
            agg_seen = True
    if not pointer_seen:
        return "named_not_resolvable"
    if all(set(r.get("snaks", {})) <= {P143, P4656} for r in refs):
        return "p143_only"
    if agg_seen:
        return "aggregator"
    if wiki_seen and not _other_pointer(refs):
        return "wikisource"
    if wiki_seen:
        return "mixed"
    return "resolvable_external"

def _other_pointer(refs):
    """A pointer that is neither a Wikimedia import nor a Wikimedia project."""
    for r in refs:
        sn = r.get("snaks", {})
        if P248 in sn and _entity_of(sn, P248) not in WIKIMEDIA_ITEMS:
            return True
        u = _entity_of(sn, P854)
        if isinstance(u, str) and "wikimedia" not in u and "wikipedia.org" not in u:
            return True
    return False

def fetch(item, prop, attempts=4):
    """One entity-API call per item. On HTTP 429 wait the service's own
    Retry-After and try again - an outage rule is obeyed, not worked around."""
    url = ("https://www.wikidata.org/w/api.php?action=wbgetentities&ids="
           + item + "&props=claims&format=json")
    for i in range(attempts):
        req = urllib.request.Request(url, headers={"User-Agent": "anselm-refcheck/0.1 (own research tool)"})
        try:
            d = json.load(urllib.request.urlopen(req, timeout=40))
            return d["entities"][item].get("claims", {}).get(prop, [])
        except urllib.error.HTTPError as e:
            if e.code != 429 or i == attempts - 1:
                raise
            wait = int(e.headers.get("Retry-After") or 65)
            print("HTTP 429 on %s - waiting %ss (attempt %d/%d)" % (item, wait, i + 1, attempts), file=sys.stderr)
            time.sleep(wait)
    return []

def census(pairs):
    counts = {}
    per_item = {}
    for item, prop in pairs:
        claims = fetch(item, prop)
        row = {}
        for c in claims:
            k = classify(c.get("references", []))
            counts[k] = counts.get(k, 0) + 1
            row[k] = row.get(k, 0) + 1
        per_item[item + ":" + prop] = {"statements": len(claims), "by_class": row}
    return counts, per_item

def selftest():
    """Known answer read by hand 5 Dec 2026 from the raw API (Q30 P1082 first claim,
    id Q30$6C24208F-...): its only reference carries P1476 (title) and nothing else."""
    hand = [{"hash": "691e6aaf5ead94fc4c6bbdc18219d8195b8c64e0",
             "snaks": {"P1476": [{"datavalue": {"type": "string", "value": "Measuring America"}}]},
             "snaks-order": ["P1476"]}]
    got = classify(hand)
    assert got == "named_not_resolvable", "hand-read case misclassified as " + got
    assert classify([]) == "unsourced"
    assert classify([{"snaks": {"P143": [{"datavalue": {"type": "wikibase-entityid",
                                                        "value": {"id": "Q328"}}}]}}]) == "p143_only"
    assert classify([{"snaks": {"P248": [{"datavalue": {"type": "wikibase-entityid",
                                                        "value": {"id": "Q328"}}}]}}]) == "wikisource"
    assert classify([{"snaks": {"P854": [{"datavalue": {"type": "string",
                                                        "value": "https://census.gov/x"}}]}}]) == "resolvable_external"
    assert classify([{"snaks": {"P248": [{"datavalue": {"type": "wikibase-entityid",
                                                        "value": {"id": "Q54121"}}}]}}]) == "aggregator"
    print("selftest ok", file=sys.stderr)

if __name__ == "__main__":
    selftest()
    pairs = [("Q30", "P1082"),      # US population - US Census claims (the title-only case)
             ("Q148", "P1082"),     # China population
             ("Q62", "P1082"),      # Rome
             ("Q908", "P1082"),     # Vienna
             ("Q76", "P569"),       # date of birth
             ("Q42", "P50")]        # heavy bot-import case
    counts, per_item = census(pairs)
    total = sum(counts.values())
    out = {"statements": total,
           "share_no_openable_pointer": round(
               100.0 * (counts.get("unsourced", 0) + counts.get("wikisource", 0)
                        + counts.get("named_not_resolvable", 0)) / total, 1) if total else None,
           "counts": counts,
           "per_item": per_item}
    print(json.dumps(out, indent=1, ensure_ascii=False))
