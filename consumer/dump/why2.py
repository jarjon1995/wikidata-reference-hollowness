"""Two decisive reads after my own instrument failed an invariant.

Inviolable: strict (title ref + no pointer ref anywhere on the statement) is a SUBSET
of loose (statement has a ref that is title-only). classes.py reported class-B strict=1;
the per-reference form reported 5; and my BIND-form for class A reported loose=0 with
strict=11 - impossible. So the instrument is wrong, not the data. These two reads fix it:
 (1) class A loose, in the filter form that works;
 (2) the five class-B loose statements' complete reference sets, read out, so the
     strict/loose gap is visible per reference instead of counted by a buggy column."""
import json, time, urllib.parse, urllib.request
EP = "https://query.wikidata.org/sparql"
UA = "Anselm-household-research/1.0 (personal research)"
def ask(q, tries=3, wait=230):
    data = urllib.parse.urlencode({"query": q, "format": "json"}).encode()
    errs = []
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(
                    EP, data=data, headers={"User-Agent": UA,
                    "Accept": "application/sparql-results+json"}), timeout=wait) as r:
                return json.load(r)["results"]["bindings"], None
        except urllib.error.HTTPError as e:
            ra = e.headers.get("Retry-After")
            errs.append({"code": e.code, "retry_after": ra,
                         "body": e.read()[:200].decode("utf8", "replace")})
            time.sleep(min(int(ra), 90) if ra else 75)
        except Exception as e:
            errs.append({"err": repr(e)[:200]}); time.sleep(75)
    return None, errs

OUT = {}
qA = """SELECT (COUNT(DISTINCT ?st) AS ?looseStatements) WHERE {
  VALUES ?e { wd:Q30 wd:Q148 wd:Q62 wd:Q908 }
  ?e p:P1082 ?st .
  ?st prov:wasDerivedFrom ?tr . ?tr pr:P1476 ?t .
  FILTER NOT EXISTS { ?tr pr:P248 ?x } FILTER NOT EXISTS { ?tr pr:P854 ?y }
  FILTER NOT EXISTS { ?tr pr:P143 ?z }
}"""
rows, err = ask(qA)
OUT["classA_loose_filterForm"] = None if rows is None else int(rows[0]["looseStatements"]["value"])
OUT["classA_loose_error"] = err
print("A loose (filter form):", OUT["classA_loose_filterForm"], "" if rows else err, flush=True)
time.sleep(75)

ids = ["wd:Q159-7130f2c1-4f8b-6e28-5fa8-032b6092c597",
       "wd:Q28-7d3e3efc-4123-ef56-7b23-8478ca12c77a",
       "wd:Q30-5FA0FEE8-9A0A-49ED-931C-133D5B8102D7",
       "wd:Q414-668dceec-48d9-46d1-bac4-ebb36c4b4b12",
       "wd:Q668-a9fed68d-4ffe-0fa8-8635-8317013c62a9"]
q5 = """SELECT ?st ?ref ?p1476 ?p248 ?p854 ?p143 WHERE {
  VALUES ?st { %s }
  ?st prov:wasDerivedFrom ?ref .
  OPTIONAL { ?ref pr:P1476 ?p1476 } OPTIONAL { ?ref pr:P248 ?p248 }
  OPTIONAL { ?ref pr:P854 ?p854 } OPTIONAL { ?ref pr:P143 ?p143 }
} ORDER BY ?st ?ref""" % " ".join(ids)
rows, err = ask(q5)
refs = {}
for r in rows or []:
    st = r["st"]["value"].split("/")[-1]
    ref = r["ref"]["value"].split("/")[-1]
    d = refs.setdefault(st, {}).setdefault(ref, {"title": False, "P248": False,
                                                 "P854": False, "P143": False})
    for k, v in (("title", "p1476"), ("P248", "p248"), ("P854", "p854"), ("P143", "p143")):
        if v in r: d[k] = True
OUT["classB_reference_detail"] = refs
OUT["detail_error"] = err
# verdict per statement
verdict = {}
for st, rr in refs.items():
    n = len(rr)
    ptr = sum(1 for v in rr.values() if v["P248"] or v["P854"] or v["P143"])
    tonly = sum(1 for v in rr.values() if v["title"] and not (v["P248"] or v["P854"] or v["P143"]))
    verdict[st] = {"refs": n, "with_pointer": ptr, "title_only_refs": tonly,
                   "strict_hollow": tonly >= 1 and ptr == 0}
OUT["classB_verdict"] = verdict
print(json.dumps(verdict, indent=1), flush=True)
json.dump(OUT, open("wikidata_hollow/dump/why2.json", "w"), indent=1)
