"""Reference census from entity RDF, reference LISTS parsed to the end of the block.

Two parser defects in a row, both found by invariants rather than by reading harder:
  (a) rdfcensus.py / truthy.py used `prov:wasDerivedFrom (wdref:[^\s;,]+)` = FIRST ref only.
  (b) My first "fix" used `prov:wasDerivedFrom\s+(.*)`, and `.` does not span a newline.
      Turtle wraps long object lists:
          prov:wasDerivedFrom wdref:A,
                  wdref:B .
      so fix (b) still saw one ref: it reported multi_ref = 0 everywhere while the raw
      dump visibly shows two-reference statements. Caught by that contradiction.
Here: take everything from the predicate to the end of the statement block.
"""
import re, os, json

POINTER = ("P248", "P854", "P143")

def blocks(text, head):
    out = {}
    for m in re.finditer(head, text, re.M):
        seg = text[m.end():]
        n = re.search(r"\n\n", seg)
        out[m.group(1)] = seg[: n.start()] if n else seg[:8000]
    return out

def refids(seg):
    i = seg.find("prov:wasDerivedFrom")
    if i < 0:
        return []
    return re.findall(r"wdref:[0-9a-f]{40}", seg[i:])

def census(path, prop):
    t = open(path, encoding="utf8").read()
    stmts = blocks(t, r"^(wds:[^\s]+) a wikibase:Statement")
    refs = blocks(t, r"^(wdref:[^\s]+) a wikibase:Reference")
    c = dict(total=0, no_ref=0, pointer=0, title_any=0, loose=0, strict=0,
             other=0, multi_ref=0, ref_slots=0, unresolved=0)
    strict_rows = []
    for k, b in stmts.items():
        if not re.search(r"\bps:%s\b" % prop, b):
            continue
        c["total"] += 1
        mine = refids(b)
        c["ref_slots"] += len(mine)
        if len(mine) > 1:
            c["multi_ref"] += 1
        if not mine:
            c["no_ref"] += 1
            continue
        for r in mine:
            if r not in refs:
                c["unresolved"] += 1
        per = []
        for r in mine:
            x = refs.get(r, "")
            per.append({"ref": r,
                        "title": (re.search(r'pr:P1476 "((?:[^"\\]|\\.)*)"', x)
                                  or [None, None])[1],
                        "pointer": [p for p in POINTER if ("pr:%s" % p) in x]})
        has_ptr = any(p["pointer"] for p in per)
        if has_ptr:
            c["pointer"] += 1
        if any(p["title"] for p in per):
            c["title_any"] += 1
        if any(p["title"] and not p["pointer"] for p in per):
            c["loose"] += 1
            if not has_ptr:
                c["strict"] += 1
                strict_rows.append({
                    "statement": k.split("/")[-1], "refs": len(mine),
                    "title_only_refs": [p["title"][:70] for p in per
                                        if p["title"] and not p["pointer"]]})
        elif not has_ptr and any(refs.get(r, "").strip() for r in mine):
            c["other"] += 1
    return c, strict_rows

out = {}
tot = {}
for item, prop in {"Q30": "P1082", "Q148": "P1082", "Q62": "P1082",
                   "Q908": "P1082"}.items():
    c, _ = census("../rdf/%s.ttl" % item, prop)
    out["A_" + item] = dict(prop=prop, **c)
    for k, v in c.items():
        tot[k] = tot.get(k, 0) + v
out["A_TOTAL_4items_P1082"] = tot
c, _ = census("../rdf/Q76.ttl", "P569")
out["Q76_P569_extra_item"] = dict(prop="P569", **c)
five = dict(tot)
for k, v in c.items():
    five[k] = five.get(k, 0) + v
out["A_TOTAL_5items_incl_Q76_P569"] = five
for item in ("Q159", "Q28", "Q30", "Q414", "Q668"):
    if not os.path.exists(item + ".ttl"):
        continue
    c, d = census(item + ".ttl", "P2046")
    out["B_" + item] = dict(c=c, strict_rows=d)
print(json.dumps(out, indent=1, ensure_ascii=False))
json.dump(out, open("fixed2.json", "w"), indent=1, ensure_ascii=False)
