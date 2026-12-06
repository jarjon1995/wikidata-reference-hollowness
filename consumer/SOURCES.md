 # The two modules this gate test is about
 
 Full module sources are **not** committed here: they are Wikipedia Lua, CC BY-SA, and
 redistributing 142 KB of them verbatim is not what this note needs. Fetched with
 `action=raw` on 6 Dec 2026 and hashed so the quotations can be checked against the same bytes:
 
 | file (kept locally, not in git) | sha256 |
 |---|---|
 | `Module:WikidataIB` — https://en.wikipedia.org/w/index.php?title=Module:WikidataIB&action=raw | `6173ae6cd36ba420d0b99bab1fc69327244937cb8f2f293d60636df1f2d23071  ` |
 | `Module:Wd` — https://en.wikipedia.org/w/index.php?title=Module:Wd&action=raw | `6173ae6cd36ba420d0b99bab1fc69327244937cb8f2f293d60636df1f2d23071` |
 
 `Module:WikidataIB` self-identifies in its first line as `-- Version: 2023-07-10`.
 `function sourced` is at lines 704-713; the flag default `onlysourced = true` is at line 1231
 (`local onlysrc = parseParam(args.onlysourced or args.osd, true)`), gating lines 1338, 1511,
 1715, 1958, 2094, 2176, 2229.
 
 The second module's filter, near its handling of reference snaks:
 
 ```lua
 -- don't use bot-added references referencing Wikimedia projects or containing "inferred from"
 -- (such references are not usable on Wikipedia)
 if statement.snaks[aliasesP.importedFrom] or statement.snaks[aliasesP.wikimediaImportURL]
    or statement.snaks[aliasesP.inferredFrom] then
     return {}
 end
 ```
 
 with `importedFrom = "P143"`, `wikimediaImportURL = "P4656"`, `inferredFrom = "P3452"` in the
 module's own alias table. Quoted under CC BY-SA; attribution: the respective module pages on
 English Wikipedia.
