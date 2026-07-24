import json, os, subprocess, zipfile, glob, tempfile, re
CACHE="cache"; WEIDU=os.path.abspath("tools/weidu.exe")
m=json.load(open("mod_manifest.json"))
# focus: multi-component mods where wrong numbers break the install
focus=["ascension","scs","spell_revisions","atweaks","tweaks_anthology","npc_ee","xan_bg2","faiths_and_powers","eet_tweaks","item_randomiser"]
def find_tp2_root(mod_id, tp2):
    # look in cache extracted folder or extract the zip
    base=os.path.basename(tp2)
    # already-extracted dir?
    for cand in [os.path.join(CACHE,mod_id), CACHE]:
        hit=glob.glob(os.path.join(cand,"**",base),recursive=True)
        if hit: return hit[0]
    z=glob.glob(os.path.join(CACHE,mod_id+".zip"))
    if z:
        d=tempfile.mkdtemp()
        try:
            with zipfile.ZipFile(z[0]) as zf: zf.extractall(d)
        except Exception as e: return None
        hit=glob.glob(os.path.join(d,"**",base),recursive=True)
        if hit: return hit[0]
    return None
for x in m["mods"]:
    if x["id"] not in focus: continue
    tp2=find_tp2_root(x["id"], x["tp2"])
    print("="*70); print(x["id"], "| manifest says:", x.get("components"))
    if not tp2: print("  !! tp2 not found in cache"); continue
    try:
        r=subprocess.run([WEIDU,tp2,"--list-components-json",os.path.dirname(tp2) if False else tp2,"0"],capture_output=True,text=True,timeout=120)
    except Exception as e:
        r=None
    # fallback to plain --list-components
    r2=subprocess.run([WEIDU,"--list-components",tp2,"0"],capture_output=True,text=True,timeout=120,cwd=os.path.dirname(tp2))
    out=r2.stdout or ""
    nums=re.findall(r"~[^~]+~\s+#\d+\s+#(\d+)\s+//\s+(.+?):", out)
    if nums:
        print("  REAL components (first 25):")
        for n,name in nums[:25]: print("     #%s  %s"%(n,name.strip()))
        print("  valid ids:", [int(n) for n,_ in nums])
    else:
        print("  (could not parse; raw head:)"); print("   "+ "\n   ".join(out.splitlines()[:6]))
