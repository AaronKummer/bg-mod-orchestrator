import json, os, subprocess, zipfile, glob, re, shutil
CFG=json.load(open("config.json")); M=json.load(open("mod_manifest.json"))
WEIDU=os.path.abspath(CFG["weidu_exe"]); CACHE=CFG["download_cache"]
BG2=CFG["bg2ee_dir"]; BG1=CFG["bg1ee_dir"]
def gdir(mod): return BG1 if mod.get("install_to")=="bg1ee" else BG2
def extract(mod_id, dest):
    z=glob.glob(os.path.join(CACHE,mod_id+".zip"))
    if not z:
        # maybe already-extracted folder in cache
        d=os.path.join(CACHE,mod_id)
        return d if os.path.isdir(d) else None
    try:
        with zipfile.ZipFile(z[0]) as zf: zf.extractall(dest)
        return dest
    except Exception as e:
        return "ERR:"+str(e)
def list_components(tp2_rel, game_dir):
    try:
        r=subprocess.run([WEIDU,"--list-components",tp2_rel,"0"],cwd=game_dir,
                         capture_output=True,text=True,timeout=180)
    except Exception as e:
        return None,"exc:"+str(e)
    out=r.stdout or ""
    comps=re.findall(r"#\d+\s+#(\d+)\s+//\s+(.+)", out)
    return comps, out[:300]
report={}
for mod in M["mods"]:
    mid=mod["id"]
    if mod.get("install_type")=="tool" or mid=="weidu": continue
    g=gdir(mod)
    ex=extract(mid, g)
    # find real tp2: prefer manifest path, else search
    want=os.path.basename(mod["tp2"]).lower()
    found=[p for p in glob.glob(os.path.join(g,"**","*.tp2"),recursive=True)]
    # match by mod id-ish or the manifest basename
    real=None
    for p in found:
        if os.path.basename(p).lower()==want: real=p; break
    if not real:
        # match any setup-*.tp2 whose folder/name contains id token
        tok=mid.split("_")[0]
        cands=[p for p in found if tok in p.lower()]
        real=cands[0] if cands else None
    entry={"manifest_tp2":mod["tp2"],"manifest_comps":mod.get("components"),"install_to":mod.get("install_to","bg2ee")}
    if not real:
        entry["status"]="NO_TP2_FOUND"; entry["archive"]= ("missing" if not ex else "extracted")
        report[mid]=entry; continue
    rel=os.path.relpath(real,g).replace("\\","/")
    entry["real_tp2"]=rel
    comps,head=list_components(rel,g)
    if comps is None:
        entry["status"]="LIST_FAIL"; entry["head"]=head
    else:
        valid=[int(n) for n,_ in comps]
        entry["valid_ids"]=valid
        names={int(n):nm.strip() for n,nm in comps}
        entry["valid_names"]={str(k):names[k] for k in valid[:60]}
        mc=mod.get("components") or []
        bad=[c for c in mc if c not in valid]
        entry["status"]="OK" if not bad else "BAD_COMPS"
        entry["invalid_comps"]=bad
        entry["tp2_fixed"]= (rel!=mod["tp2"])
    report[mid]=entry
json.dump(report,open("fix_report.json","w"),indent=2)
# compact summary
print("%-22s %-12s %-10s %s"%("MOD","STATUS","tp2_fixed","invalid_comps"))
for mid,e in report.items():
    print("%-22s %-12s %-10s %s"%(mid,e.get("status","?"),e.get("tp2_fixed",""),e.get("invalid_comps","")))
