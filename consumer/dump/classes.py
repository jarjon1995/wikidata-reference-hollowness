"""Identical predicates, two classes, so the published 41% can be read as what it
is a number OF. Same six counts computed in ONE query per class by binding EXISTS
as booleans and summing them - no per-predicate repeat, so fewer requests.

Class A: the four published P1082 items (Q30, Q148, Q62, Q908) - population.
Class B: every item with P31 = Q6256 (sovereign state), property P2046 (area).
Both ask: total statements, with a reference, without, with an openable pointer
(P248 or P854 or P143), carrying a title (P1476), title-only.
"""
import json, time, urllib.parse, urllib.request

EP = "https://query.wikidata.org/sparql"
UA = "Anselm-household-research/1.0 (personal research)"

def ask(q, tries=3, wait=220):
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
            time.sleep(min(int(ra), 90) if ra else 25)
        except Exception as e:
            errs.append({"err": repr(e)[:200]}); time.sleep(25)
    return None, errs

# one query, six counts, via boolean bindings
SHAPE = """SELECT (COUNT(?st) AS ?total) (SUM(?bRef) AS ?anyRef) (SUM(?bNo) AS ?noRef)
 (SUM(?bPtr) AS ?pointer) (SUM(?bTit) AS ?titleAny) (SUM(?bTOnly) AS ?titleOnly)
WHERE {
  VALUES ?e { %s }
  ?e p:%s ?st .
  BIND(EXISTS { ?st prov:wasDerivedFrom ?r } AS ?hasRef)
  BIND(xsd:integer(?hasRef) AS ?bRef)
  BIND(xsd:integer(! ?hasRef) AS ?bNo)
  BIND(EXISTS { ?st prov:wasDerivedFrom ?a . ?a pr:P248 ?x } AS ?p248)
  BIND(EXISTS { ?st prov:wasDerivedFrom ?b . ?b pr:P854 ?x } AS ?p854)
  BIND(EXISTS { ?st prov:wasDerivedFrom ?c . ?c pr:P143 ?x } AS ?p143)
  BIND(xsd:integer(?p248 || ?p854 || ?p143) AS ?bPtr)
  BIND(EXISTS { ?st prov:wasDerivedFrom ?d . ?d pr:P1476 ?t } AS ?hasTit)
  BIND(xsd:integer(?hasTit) AS ?bTit)
  BIND(xsd:integer(?hasTit && ! ?p248 && ! ?p854 && ! ?p143) AS ?bTOnly)
}"""

out = {}
b, err = ask("SELECT ?e WHERE { ?e wdt:P31 wd:Q6256 }")
if b is None:
    out["class_B_members_error"] = err
else:
    ids = sorted(r["e"]["value"].split("/")[-1] for r in b)
    out["class_B_n"] = len(ids)
    jobs = [("class_A_P1082_4items", "wd:Q30 wd:Q148 wd:Q62 wd:Q908", "P1082"),
            ("class_B_P2046_states", " ".join("wd:" + i for i in ids), "P2046")]
    for name, vals, prop in jobs:
        rows, err = ask(SHAPE % (vals, prop))
        if rows is None:
            out[name] = None; out[name + "_error"] = err
        else:
            out[name] = {k: (int(v["value"]) if v["value"].isdigit() else v["value"])
                         for k, v in rows[0].items()}
        print(name, out[name], "" if rows else err, flush=True)
        time.sleep(10)
json.dump(out, open("wikidata_hollow/dump/classes.json", "w"), indent=1)
