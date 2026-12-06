"""Why do two of my own runs an hour apart give title_only = 5 and 1 for the same
class of items? Test the definitional difference on the data rather than choosing.
  loose  : the statement has AT LEAST ONE reference that carries P1476 and no pointer
  strict : it has a title reference AND no pointer reference anywhere on the statement
A row can be loose-true and strict-false only if it ALSO carries a pointer reference.
Two requests total, 1 req/min respected (the service's own rule)."""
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
# 1. class B, loose rows, with how many pointer refs each such statement carries
qB = """SELECT ?e ?st (SAMPLE(?t) AS ?title)
 (COUNT(DISTINCT ?anyRef) AS ?allRefs)
 (COUNT(DISTINCT ?ptrRef) AS ?ptrRefs)
WHERE {
  ?e wdt:P31 wd:Q6256 .
  ?e p:P2046 ?st .
  ?st prov:wasDerivedFrom ?tr . ?tr pr:P1476 ?t .
  FILTER NOT EXISTS { ?tr pr:P248 ?x } FILTER NOT EXISTS { ?tr pr:P854 ?y }
  FILTER NOT EXISTS { ?tr pr:P143 ?z }
  ?st prov:wasDerivedFrom ?anyRef .
  OPTIONAL { ?anyRef pr:P248 ?a } OPTIONAL { ?anyRef pr:P854 ?b }
  OPTIONAL { ?anyRef pr:P143 ?c }
  BIND(COALESCE(?a, ?b, ?c) AS ?ptrHit)
  BIND(IF(BOUND(?ptrHit), ?anyRef, <http://example.org/none>) AS ?ptrRef)
} GROUP BY ?e ?st ORDER BY ?e"""
rows, err = ask(qB)
OUT["classB_loose_rows"] = None if rows is None else [
  {"item": r["e"]["value"].split("/")[-1],
   "statement": r["st"]["value"].split("/")[-1].split("$")[0],
   "title": r["title"]["value"][:80],
   "refs_total": int(r["allRefs"]["value"]),
   "refs_with_pointer": int(r["ptrRefs"]["value"])} for r in rows]
OUT["classB_error"] = err
print("B loose rows:", 0 if rows is None else len(rows), "" if rows else err, flush=True)
time.sleep(75)

# 2. class A, same two definitions side by side
qA = """SELECT (SUM(?loose) AS ?looseN) (SUM(?strict) AS ?strictN) (COUNT(?st) AS ?total) WHERE {
  VALUES ?e { wd:Q30 wd:Q148 wd:Q62 wd:Q908 }
  ?e p:P1082 ?st .
  BIND(EXISTS { ?st prov:wasDerivedFrom ?tr . ?tr pr:P1476 ?t .
     FILTER NOT EXISTS { ?tr pr:P248 ?x } FILTER NOT EXISTS { ?tr pr:P854 ?y }
     FILTER NOT EXISTS { ?tr pr:P143 ?z } } AS ?L)
  BIND(EXISTS { ?st prov:wasDerivedFrom ?d . ?d pr:P1476 ?t2 } AS ?hasT)
  BIND(EXISTS { ?st prov:wasDerivedFrom ?c . ?c pr:P248 ?x2 } AS ?p248)
  BIND(EXISTS { ?st prov:wasDerivedFrom ?c2 . ?c2 pr:P854 ?x3 } AS ?p854)
  BIND(EXISTS { ?st prov:wasDerivedFrom ?c3 . ?c3 pr:P143 ?x4 } AS ?p143)
  BIND(xsd:integer(?L) AS ?loose)
  BIND(xsd:integer(?hasT && ! ?p248 && ! ?p854 && ! ?p143) AS ?strict)
}"""
rows, err = ask(qA)
OUT["classA_loose_vs_strict"] = None if rows is None else {k: v["value"] for k, v in rows[0].items()}
OUT["classA_error"] = err
print("A:", OUT["classA_loose_vs_strict"], "" if rows else err, flush=True)
json.dump(OUT, open("wikidata_hollow/dump/why.json", "w"), indent=1)
