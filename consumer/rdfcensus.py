"""Census of reference structure read straight from the entity RDF Turtle
(https://www.wikidata.org/wiki/Special:EntityData/Q<id>.ttl) -- the serialization a
machine consumer is handed. No WDQS involved, so the outage rate limit cannot block it.

Why: my earlier graph-wide attempt used pq:P1476 / pq:P248, i.e. QUALIFIER namespace.
Reference property assertions live in the pr: namespace (prov:wasDerivedFrom ->
wdref:...). A query on pq:P1476 asks the wrong question and finds almost nothing.
"""
import re, sys, os

ITEMS = {"Q30": "P1082", "Q148": "P1082", "Q62": "P1082", "Q908": "P1082", "Q76": "P569"}
POINTER = ("P248", "P854", "P143")  # imported from / URL / published in


def blocks(text, head):
    out = {}
    for m in re.finditer(head, text, re.M):
        seg = text[m.end():m.end() + 4000]
        n = re.search(r"\n\n", seg)
        out[m.group(1)] = seg[: n.start()] if n else seg
    return out


def run(path):
    item = os.path.basename(path).split(".")[0]
    prop = ITEMS[item]
    t = open(path, encoding="utf-8").read()
    stmts = blocks(t, r"^(wds:[^\s]+) a wikibase:Statement")
    refs = blocks(t, r"^(wdref:[^\s]+) a wikibase:Reference")
    tot = noref = ptr = titleonly = other = 0
    pq1476 = pq248 = pr1476 = 0
    for k, b in stmts.items():
        if not re.search(r"\bps:%s\b" % prop, b):
            continue
        tot += 1
        if "pq:P1476" in b:
            pq1476 += 1
        if "pq:P248" in b:
            pq248 += 1
        mine = re.findall(r"prov:wasDerivedFrom (wdref:[^\s;,]+)", b)
        if not mine:
            noref += 1
            continue
        rb = "".join(refs.get(r, "") for r in mine)
        if "pr:P1476" in rb:
            pr1476 += 1
        if any(("pr:%s" % p) in rb for p in POINTER):
            ptr += 1
        elif "pr:P1476" in rb:
            titleonly += 1
        elif rb.strip():
            other += 1
        else:
            other += 1
    return dict(item=item, prop=prop, stmts=tot, no_ref=noref, with_pointer=ptr,
                title_only=titleonly, other_ref=other,
                stmt_qual_P1476=pq1476, stmt_qual_P248=pq248, stmt_ref_P1476=pr1476)


rows = [run(p) for p in sys.argv[1:]]
for r in rows:
    print(r)
keys = [k for k in rows[0] if k not in ("item", "prop")]
print("TOTAL", {k: sum(r[k] for r in rows) for k in keys})
