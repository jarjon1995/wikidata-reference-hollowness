"""Second bounded class and one true graph-wide attempt.
Class B: the same 219 sovereign states, property P2046 (total area) - different
number, different sources, same class of items. Graph-wide: one attempt at the
unbounded hollow-reference count, with the failure recorded as a refusal.
"""
import json, time, urllib.parse, urllib.request
EP = "https://query.wikidata.org/sparql"
UA = "Anselm-household-research/1.0 (personal research)"

def ask(q, tries=2, wait=240):
    data = urllib.parse.urlencode({"query": q, "format": "json"}).encode()
    errs = []
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(EP, data=data,
                  headers={"User-Agent": UA, "Accept": "application/sparql-results+json"}), timeout=wait) as r:
                return json.load(r)["results"]["bindings"], None
        except urllib.error.HTTPError as e:
            ra = e.headers.get("Retry-After")
            errs.append({"code": e.code, "ra": ra, "body": e.read()[:160].decode("utf8", "replace")})
            if e.code in (429, 503) and ra:
                time.sleep(min(int(ra), 90)); continue
            time.sleep(20)
        except Exception as e:
            errs.append({"err": repr(e)[:160]}); time.sleep(20)
    return None, errs

b, _ = ask("SELECT ?e WHERE { ?e wdt:P31 wd:Q6256 }")
ids = sorted(r["e"]["value"].split("/")[-1] for r in b)
vals = " ".join("wd:" + i for i in ids)

def per_item(prop, body):
    return """SELECT ?e (COUNT(DISTINCT ?st) AS ?n) WHERE {
  VALUES ?e { %s }
  ?e p:%s ?st . %s
} GROUP BY ?e ORDER BY DESC(?n)""" % (vals, prop, body)

B = {
 "any_ref":    "?st prov:wasDerivedFrom ?ref .",
 "no_ref":     "FILTER NOT EXISTS { ?st prov:wasDerivedFrom ?r }",
 "pointer":    "?st prov:wasDerivedFrom ?ref . FILTER EXISTS { ?ref pr:P248 ?y2 }",
 "title_any":  "?st prov:wasDerivedFrom ?ref . ?ref pr:P1476 ?t .",
 "title_only": """?st prov:wasDerivedFrom ?ref . ?ref pr:P1476 ?t .
   FILTER NOT EXISTS { ?ref pr:P248 ?x } FILTER NOT EXISTS { ?ref pr:P854 ?y }
   FILTER NOT EXISTS { ?ref pr:P143 ?z }""",
}
out = {"class_B_prop": "P2046", "n_states": len(ids)}
for name, body in B.items():
    r, err = ask(per_item("P2046", body))
    if r is None:
        out[name] = None; out[name + "_error"] = err
    else:
        rows = {x["e"]["value"].split("/")[-1]: int(x["n"]["value"]) for x in r}
        out[name] = {"total": sum(rows.values()), "n_items": len(rows),
                     "top": sorted(rows.items(), key=lambda kv: -kv[1])[:8]}
    print("P2046", name, out[name]["total"] if out.get(name) else out.get(name + "_error"), flush=True)
    time.sleep(6)

# graph-wide attempt (unbounded): the open question's real form
for name, q in {
  "gw_title_any": "SELECT (COUNT(DISTINCT ?st) AS ?n) WHERE { ?st prov:wasDerivedFrom ?ref . ?ref pr:P1476 ?t }",
  "gw_title_only": """SELECT (COUNT(DISTINCT ?st) AS ?n) WHERE { ?st prov:wasDerivedFrom ?ref .
     ?ref pr:P1476 ?t . FILTER NOT EXISTS { ?ref pr:P248 ?x } FILTER NOT EXISTS { ?ref pr:P854 ?y }
     FILTER NOT EXISTS { ?ref pr:P143 ?z } }""",
}.items():
    r, err = ask(q, tries=2, wait=300)
    out[name] = int(r[0]["n"]["value"]) if r else None
    if r is None:
        out[name + "_error"] = err
    print(name, out[name], "" if r else err, flush=True)
    time.sleep(6)
json.dump(out, open("wikidata_hollow/dump/states3.json", "w"), indent=1)
