import json,os,urllib.request,urllib.error
CACHE="cache"
def head_ok(url):
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"bg-orch","Accept":"application/vnd.github+json"})
        urllib.request.urlopen(req,timeout=30); return True
    except Exception: return False
def dl(url,dest):
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
    with urllib.request.urlopen(req,timeout=180) as r, open(dest,"wb") as f:
        data=r.read(); f.write(data); return len(data)
# candidate github repos for the non-github mods
cands={
 "atweaks":["SpellholdStudios/aTweaks","InfinityMods/aTweaks"],
 "emily":["Skitia/Emily","Skitia/EmilyNPC"],
 "angelo":["Gibberlings3/Angelo","Pocket-Plane-Group/Angelo"],
 "amber":["Gibberlings3/Amber","Pocket-Plane-Group/Amber"],
}
for mid,repos in cands.items():
    if os.path.exists(os.path.join(CACHE,mid+".zip")): print(mid,"cached"); continue
    done=False
    for repo in repos:
        for br in ("master","main"):
            url=f"https://codeload.github.com/{repo}/zip/refs/heads/{br}"
            try:
                sz=dl(url,os.path.join(CACHE,mid+".zip")); print("  %-10s OK %s %s %dKB"%(mid,repo,br,sz//1024)); done=True; break
            except Exception as e: pass
        if done: break
    if not done: print("  %-10s no github mirror found"%mid)
# probe weasel direct-download resolvability
for mid,slug in [("tales_deep_gardens","tales-of-the-deep-gardens"),("verrsza_bg1","verrsza-bg1ee"),("verrsza_bg2","verrsza-bg2ee")]:
    url=f"https://downloads.weaselmods.net/download/{slug}/"
    print("  weasel %-16s reachable=%s (needs page-scrape/redirect handling)"%(mid, head_ok(url)))
