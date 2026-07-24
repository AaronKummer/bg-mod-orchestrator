import json
M=json.load(open("mod_manifest.json")); R=json.load(open("fix_report.json"))
# curated MAX selections (intersected with real valid ids for safety)
def valid(mid): return set(R.get(mid,{}).get("valid_ids") or [])
CURATED={
 "ascension":[0,10,20,30,40,50,1000,1100,1200,1300,1400,1500],
 "spell_revisions":[0,10,20,30,55,60,65,70],
 "xan_bg2":[0],
 "kivan_deheriana":[100],
 # SCS max-tactical: known-good prior set + smarter enemies + improved encounters + tactical challenges
 "scs":[5000,5900,6000,6010,6020,6030,6040,6100,6200,6300,6310,6320,
        6500,6510,6520,6540,6550,6560,6570,6580,6590,
        7000,7010,7020,7030,7040,7050,7060,7070,7080,7090,7100,7110,7130,7140,7150,
        7200,7210,7220,7230,7250,
        8000,8010,8020,8040,8050,8060,8070,8080,8090,8100,8110,8120,8130,8140,8150,8160,8170,8180,8190],
}
needs_download=[]; fixed_tp2=0; fixed_comp=0; deferred=[]
for mod in M["mods"]:
    mid=mod["id"]; e=R.get(mid,{})
    # 1) fix tp2 to real path
    if e.get("real_tp2") and e["real_tp2"]!=mod.get("tp2"):
        mod["tp2"]=e["real_tp2"]; fixed_tp2+=1
    # 2) fix components
    if mid in CURATED:
        v=valid(mid)
        sel=[c for c in CURATED[mid] if not v or c in v]
        mod["components"]=sel; fixed_comp+=1
    # 3) defer the finicky/mis-detected ones for a careful second pass
    if mid in ("faiths_and_powers","npc_ee"):
        deferred.append(mid); mod["_defer"]=True
    # 4) flag not-cached
    if e.get("status")=="NO_TP2_FOUND":
        needs_download.append(mid)
json.dump(M,open("mod_manifest.json","w"),indent=2)
json.dump({"needs_download":needs_download,"deferred":deferred},open("_todo.json","w"),indent=2)
print("tp2 paths fixed:",fixed_tp2,"| component lists fixed:",fixed_comp)
print("deferred (careful pass):",deferred)
print("needs download (%d):"%len(needs_download), needs_download)
