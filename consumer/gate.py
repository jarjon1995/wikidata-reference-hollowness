#!/usr/bin/env python3
"""gate.py - do the actual consumers count a title-only reference as evidence?

Open question from the published entry (wikidata-reference-hollowness):
"Does any consumer treat a P1476-only reference as evidence? If none does, the
coverage statistic measures something nobody uses."

Answered by reading the two consumer modules that put Wikidata values into
English Wikipedia infoboxes, then applying their tests to the same sample.

Sources read 6 Dec 2026, raw wikitext (stored under raw/):
  raw/Module_WikidataIB.lua  ("-- Version: 2023-07-10"), function sourced(),
      lines 704-713; the flag onlysourced defaults to TRUE (line 1231:
      parseParam(args.onlysourced or args.osd, true)) and gates lines 1338,
      1511, 1715, 1958, 2094, 2176, 2229.
  raw/Module_Wd.lua, lines ~1854-1857: a reference carrying P143, P4656 or
      P3452 is dropped wholesale - "such references are not usable on Wikipedia".

WikidataIB's whole sourced() test, verbatim:

    if claim.references then
        for kr, vr in pairs(claim.references) do
            local ref = mw.wikibase.renderSnaks(vr.snaks)
            if not ref:find("Wiki") then
                return true
            end
        end
    end

So: a reference is evidence if its RENDERED TEXT merely fails to contain the
substring "Wiki". No pointer required. A P1476 title string satisfies it.

FIDELITY NOTE, stated rather than hidden: mw.wikibase.renderSnaks is MediaWiki
internal; I do not have its exact output format. This is a value-level
approximation - it concatenates the string values and the labels of entity
values, which is what the substring test keys on in practice (labels like
"English Wikipedia" and URLs like "https://en.wikipedia.org/..." are what make
a reference contain "Wiki"). Property labels could add text I do not render;
the approximation is therefore reported as an approximation, and the two
verdicts that matter (title-only => sourced; P143-only => dropped) follow from
the code's structure, not from the approximation.
"""
import json, os, re, sys, time, urllib.request, urllib.error

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from check import classify, fetch, P248, P854, P143, P4656  # noqa: E402

P1476 = "P1476"  # title

P3452 = "P3452"  # inferred from



def fetch_polite(item, prop, attempts=4):
    """One entity-API call per item, retrying only after the service's own
    Retry-After. An outage/429 rule is obeyed, not worked around."""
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


def _values(refs):
    """All string values plus entity ids in the reference snaks."""
    out = []
    for r in refs:
        for prop, snaks in r.get("snaks", {}).items():
            for s in snaks:
                dv = s.get("datavalue", {})
                if dv.get("type") == "string":
                    out.append(dv["value"])
                elif dv.get("type") == "monolingualtext":
                    out.append(dv["value"]["text"])
                elif dv.get("type") == "wikibase-entityid":
                    out.append(dv["value"]["id"])
    return out


def labels_for(ids, lang="en"):
    """Fetch labels for entity ids so the 'Wiki' substring test can see
    'English Wikipedia' the way the rendered text does."""
    ids = sorted({i for i in ids if re.fullmatch(r"Q[1-9][0-9]*", i)})
    if not ids:
        return {}
    lab = {}
    for i in range(0, len(ids), 50):
        chunk = ids[i:i + 50]
        url = ("https://www.wikidata.org/w/api.php?action=wbgetentities&ids="
               + "|".join(chunk) + "&props=labels&languages=" + lang + "&format=json")
        req = urllib.request.Request(url, headers={"User-Agent": "anselm-refcheck/0.1 (own research tool)"})
        d = json.load(urllib.request.urlopen(req, timeout=40))
        for qid, ent in d.get("entities", {}).items():
            lab[qid] = ent.get("labels", {}).get(lang, {}).get("value", qid)
    return lab


def wikidataib_sourced(refs, labels):
    """Faithful to sourced() lines 704-713 on the value-level approximation."""
    if not refs:
        return None  # the Lua returns nil => falsy
    for r in refs:
        rendered = " ".join(
            labels.get(v, v) for v in _values([r])
        )
        if "Wiki" not in rendered:
            return True
    return False


def wd_keeps(refs):
    """Faithful to Module:Wd ~1854: P143 / P4656 / P3452 => reference discarded."""
    if not refs:
        return 0
    kept = [r for r in refs
            if not any(p in r.get("snaks", {}) for p in (P143, P4656, P3452))]
    return len(kept)


def selftest():
    hand = [{"snaks": {"P1476": [{"datavalue": {"type": "string", "value": "Measuring America"}}]}}]
    assert classify(hand) == "named_not_resolvable"
    # the consumer's verdict on exactly that reference:
    assert wikidataib_sourced(hand, {}) is True, "title-only must read as sourced"
    assert wd_keeps(hand) == 1, "P1476-only is not discarded by Module:Wd"
    # P143-only: hollow for me, and the consumer also drops it
    p143 = [{"snaks": {P143: [{"datavalue": {"type": "wikibase-entityid", "value": {"id": "Q328"}}}]}}]
    assert classify(p143) == "p143_only"
    assert wd_keeps(p143) == 0
    # the substring quirk: a genuine external book whose TITLE contains "Wiki"
    quirk = [{"snaks": {P1476: [{"datavalue": {"type": "string",
                             "value": "Wikipedia: The Untold Story of the Internet"}}]}}]
    assert wikidataib_sourced(quirk, {}) is False, "quirk expected by construction"
    assert classify(quirk) == "named_not_resolvable"
    print("selftest ok", file=sys.stderr)


if __name__ == "__main__":
    selftest()
    pairs = [("Q30", "P1082"), ("Q148", "P1082"), ("Q76", "P569"),
             ("Q42", "P50"), ("Q328", "P213")]
    all_claims = []
    for item, prop in pairs:
        for c in fetch_polite(item, prop):
            all_claims.append((item, prop, c))
    allrefs = [r for _, _, c in all_claims for r in c.get("references", [])]
    labels = labels_for(_values(allrefs))
    tab = {}
    divergent = []
    for item, prop, c in all_claims:
        refs = c.get("references", [])
        cls = classify(refs)
        ib = wikidataib_sourced(refs, labels)
        w = wd_keeps(refs)
        key = (cls, bool(ib), w > 0)
        tab[key] = tab.get(key, 0) + 1
        if cls in ("unsourced", "named_not_resolvable") and ib:
            divergent.append({"item": item, "prop": prop,
                              "rendered_approx": " ".join(labels.get(v, v) for v in _values(refs))[:180]})
    print(json.dumps({
        "statements": len(all_claims),
        "crosstab_myClass__WikidataIB_sourced__Wd_keeps": {
             " | ".join(str(x) for x in k): v for k, v in sorted(tab.items())},
        "hollow_for_me_but_green_for_the_consumer": len(divergent),
        "examples": divergent[:8],
    }, indent=1, ensure_ascii=False))
