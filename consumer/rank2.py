"""Rank distribution measured correctly (rank.py had a key bug: it wrote
out[rank-name] = out.get(rank.lower()) so most counts landed as 0)."""
import re, json
def blocks(t,h):
    o={}
    for m in re.finditer(h,t,re.M):
        s=t[m.end():]; n=re.search(r"\n\n",s); o[m.group(1)]=s[:n.start()] if n else s[:8000]
    return o
POINTER=("P248","P854","P143")
def run(path,prop,only=None):
    t=open(path,encoding="utf8").read()
    st=blocks(t,r"^(wds:[^\s]+) a wikibase:Statement"); rf=blocks(t,r"^(wdref:[^\s]+) a wikibase:Reference")
    cnt={"NormalRank":0,"PreferredRank":0,"DeprecatedRank":0}
    hollow={"NormalRank":0,"PreferredRank":0,"DeprecatedRank":0}
    loose={"NormalRank":0,"PreferredRank":0,"DeprecatedRank":0}
    for k,b in st.items():
        if not re.search(r"\bps:%s\b"%prop,b): continue
        if only and k.split("/")[-1] not in only: pass
        rank=(re.search(r"wikibase:rank wikibase:(\w+)",b) or [None,"?"])[1]
        cnt[rank]=cnt.get(rank,0)+1
        i=b.find("prov:wasDerivedFrom")
        mine=re.findall(r"wdref:[0-9a-f]{40}", b[i:]) if i>=0 else []
        per=[(bool(re.search(r"pr:P1476\b",rf.get(r,""))), any(("pr:%s"%p) in rf.get(r,"") for p in POINTER)) for r in mine]
        if any(a and not c for a,c in per):
            loose[rank]=loose.get(rank,0)+1
            if not any(c for _,c in per): hollow[rank]=hollow.get(rank,0)+1
    return cnt,hollow,loose
tot={"cnt":{"NormalRank":0,"PreferredRank":0,"DeprecatedRank":0},
     "hollow":{"NormalRank":0,"PreferredRank":0,"DeprecatedRank":0},
     "loose":{"NormalRank":0,"PreferredRank":0,"DeprecatedRank":0}}
for i in ("Q30","Q148","Q62","Q908"):
    c,h,l=run("../rdf/%s.ttl"%i,"P1082")
    for k in tot: 
        for r in tot[k]: tot[k][r]+=c[r] if k=="cnt" else (h[r] if k=="hollow" else l[r])
btot={"cnt":{"NormalRank":0,"PreferredRank":0,"DeprecatedRank":0},
      "hollow":{"NormalRank":0,"PreferredRank":0,"DeprecatedRank":0},
      "loose":{"NormalRank":0,"PreferredRank":0,"DeprecatedRank":0}}
for i in ("Q159","Q28","Q30","Q414","Q668"):
    c,h,l=run("%s.ttl"%i,"P2046")
    for k in btot:
        for r in btot[k]: btot[k][r]+=c[r] if k=="cnt" else (h[r] if k=="hollow" else l[r])
print(json.dumps({"class_A_4items_P1082":tot,"class_B_5listed_items_P2046":btot},indent=1))
json.dump({"class_A_4items_P1082":tot,"class_B_5listed_items_P2046":btot},open("rank2.json","w"),indent=1)
