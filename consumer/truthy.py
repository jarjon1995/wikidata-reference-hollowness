"""Reference hollowness at the layer a machine consumer actually reads.

The entity RDF has two layers: full statements (wds:/ps:/prov:wasDerivedFrom ->
wdref:) and "truthy" statements (wdt:), which per the RDF Dump Format are "the
best non-deprecated rank for a given property" -- preferred if any exists,
otherwise all normal-rank, deprecated excluded, and qualifiers ignored.

A consumer that reads wdt: gets value only, with no reference at all. One that
follows p: gets the full statement plus its references. This measures both the
full-statement census and the truthy subset, per item and property.
"""
import re, sys, glob

POINTER = ("P248", "P854", "P143")  # imported from / URL / published in


def parse(text):
    refs, stmts = {}, {}
    for blk in text.split("\n\n"):
        m = re.match(r"^(wdref:\S+) a wikibase:Reference\b", blk)
        if m:
            refs[m.group(1)] = blk
            continue
        m = re.match(r"^(wds:\S+) a wikibase:Statement\b", blk)
        if m:
            typelist = blk[: blk.index(";", blk.index("wikibase:Statement"))]
            stmts[m.group(1)] = (blk, "wikibase:BestRank" in typelist)
    return refs, stmts


def classify(blk, refs):
    mine = re.findall(r"prov:wasDerivedFrom (wdref:[^\s;,]+)", blk)
    if not mine:
        return "no_ref"
    rb = "".join(refs.get(r, "") for r in mine)
    if any(("pr:%s" % p) in rb for p in POINTER):
        return "pointer"
    if "pr:P1476" in rb:
        return "title_only"
    return "other_ref"


def run(path, prop):
    refs, stmts = parse(open(path, encoding="utf-8").read())
    item = path.split(".")[0]
    out = {"all": {}, "truthy": {}}
    for k, (blk, best) in stmts.items():
        if not re.search(r"\bps:%s\b" % prop, blk):
            continue
        c = classify(blk, refs)
        out["all"][c] = out["all"].get(c, 0) + 1
        if best:
            out["truthy"][c] = out["truthy"].get(c, 0) + 1
    # also: how many wdt: triples of that property does the file itself publish
    out["wdt_triples"] = len(re.findall(r"^\t?wdt:%s " % prop, open(path, encoding="utf-8").read(), re.M))
    return item, prop, out


if __name__ == "__main__":
    pairs = [  # run against entity RDF saved from Special:EntityData/pairs = [lt;idpairs = [gt;.ttl("Q30.ttl", "P1082"), ("Q148.ttl", "P1082"), ("Q62.ttl", "P1082"),
             ("Q908.ttl", "P1082"), ("Q76.ttl", "P569")]
    for p, prop in pairs:
        item, prop, o = run(p, prop)
        print(item, prop, o)
