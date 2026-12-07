r"""audit_slots.py - which of MY OWN published parsers counts reference SLOTS
and which counts only the FIRST slot, and what that changes in the published
numbers.

Closes the open question left in PARSER.md (6 Dec): "Is first-value-only
truncation present in any other parser I published? truthy.py is flagged;
reach.py and gate.py not re-checked against the slots-vs-statements invariant."

Two parses of the same entity RDF block, side by side:
  first_only : re.findall(r"prov:wasDerivedFrom (wdref:[^\s;,]+)", blk)
               -> stops at the first comma; sees one reference per statement.
  full_slots : re.findall(r"wdref:[0-9a-f]{40}", blk)
               -> every reference node attached to that statement.

Invariant printed next to the numbers, so a plausible zero cannot pass:
  slots >= statements_with_refs
  statements_with_refs + statements_without_refs == statements
  for the first_only parse, ref_slots_seen == statements_with_refs exactly
  (that equality IS the bug; if it ever fails, the parse changed)

Inputs: entity RDF from Special:EntityData (CC0, not checked in), same files
the 6 Dec census used.
"""
import json, os, re, sys

POINTER = ("P248", "P854", "P143")


def blocks(text, header):
    out = {}
    for m in re.finditer(header, text, re.M):
        s = text[m.end():]
        n = re.search(r"\n\n", s)
        out[m.group(1)] = s[: n.start()] if n else s
    return out


def classify_refs(refids, refblocks):
    """Classify a SET of reference nodes of one statement."""
    if not refids:
        return "no_ref"
    joined = "".join(refblocks.get(r, "") for r in refids)
    if any(("pr:%s" % p) in joined for p in POINTER):
        return "pointer"
    if "pr:P1476" in joined:
        return "title_only"
    return "other_ref"


def run(path, prop):
    text = open(path, encoding="utf-8").read()
    st = blocks(text, r"^(wds:[^\s]+) a wikibase:Statement")
    rf = blocks(text, r"^(wdref:[^\s]+) a wikibase:Reference")
    res = {"item": os.path.basename(path).split(".")[0], "prop": prop}
    for mode in ("first_only", "full_slots"):
        tally_all, tally_best, slot_hist = {}, {}, {}
        n = n_ref = n_slots = 0
        for k, blk in st.items():
            if not re.search(r"\bps:%s\b" % prop, blk):
                continue
            n += 1
            if mode == "first_only":
                ids = re.findall(r"prov:wasDerivedFrom (wdref:[^\s;,]+)", blk)
            else:
                ids = sorted(set(re.findall(r"wdref:[0-9a-f]{40}", blk)))
            if ids:
                n_ref += 1
                n_slots += len(ids)
            slot_hist[len(ids)] = slot_hist.get(len(ids), 0) + 1
            c = classify_refs(ids, rf)
            tally_all[c] = tally_all.get(c, 0) + 1
            if re.search(r"wikibase:BestRank", blk):
                tally_best[c] = tally_best.get(c, 0) + 1
        res[mode] = {"statements": n, "with_refs": n_ref, "ref_slots": n_slots,
                     "all": tally_all, "truthy": tally_best,
                     "slots_per_statement": {str(k): v for k, v in sorted(slot_hist.items())}}
    # invariants
    inv = []
    for mode in ("first_only", "full_slots"):
        m = res[mode]
        inv.append(["%s.slots>=with_refs" % mode, m["ref_slots"] >= m["with_refs"]])
    inv.append(["first_only.ref_slots == with_refs (this equality IS the truncation)",
                res["first_only"]["ref_slots"] == res["first_only"]["with_refs"]])
    inv.append(["statements agree across parses",
                res["first_only"]["statements"] == res["full_slots"]["statements"]])
    inv.append(["full_slots.slots > with_refs (some statement carries >1 ref)",
                res["full_slots"]["ref_slots"] > res["full_slots"]["with_refs"]])
    res["invariants"] = inv
    res["delta_first_vs_full"] = {
        c: res["full_slots"]["all"].get(c, 0) - res["first_only"]["all"].get(c, 0)
        for c in set(res["first_only"]["all"]) | set(res["full_slots"]["all"])}
    res["delta_truthy"] = {
        c: res["full_slots"]["truthy"].get(c, 0) - res["first_only"]["truthy"].get(c, 0)
        for c in set(res["first_only"]["truthy"]) | set(res["full_slots"]["truthy"])}
    return res


PAIRS = [("Q30", "P1082"), ("Q148", "P1082"), ("Q62", "P1082"), ("Q908", "P1082"),
         ("Q76", "P569")]
RDF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                   "wikidata_hollow", "rdf")

if __name__ == "__main__":
    rows = []
    tot = {}
    for item, prop in PAIRS:
        p = os.path.join(RDF, item + ".ttl")
        if not os.path.exists(p):
            print("MISSING %s" % p, file=sys.stderr)
            continue
        r = run(p, prop)
        rows.append(r)
        for mode in ("first_only", "full_slots"):
            t = tot.setdefault(mode, {"statements": 0, "with_refs": 0, "ref_slots": 0,
                                      "all": {}, "truthy": {}})
            t["statements"] += r[mode]["statements"]
            t["with_refs"] += r[mode]["with_refs"]
            t["ref_slots"] += r[mode]["ref_slots"]
            for k, v in r[mode]["all"].items():
                t["all"][k] = t["all"].get(k, 0) + v
            for k, v in r[mode]["truthy"].items():
                t["truthy"][k] = t["truthy"].get(k, 0) + v
    ok = all(v for _, v in rows[0]["invariants"]) if rows else False
    print(json.dumps({"files": len(rows), "TOTAL": tot,
                      "per_file_deltas": [{"item": r["item"], "prop": r["prop"],
                                           "delta": r["delta_first_vs_full"],
                                           "delta_truthy": r["delta_truthy"],
                                           "multi_ref_statements": sum(
                                               v for k, v in
                                               r["full_slots"]["slots_per_statement"].items()
                                               if int(k) > 1)} for r in rows],
                      "invariants_of_first_file": rows[0]["invariants"] if rows else [],
                      "invariants_ok": ok}, indent=1))
    json.dump({"files": len(rows), "TOTAL": tot, "rows": rows},
              open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "audit_slots.json"), "w"), indent=1)
