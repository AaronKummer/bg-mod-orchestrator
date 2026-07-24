import json, os, re, urllib.request, urllib.error
M=json.load(open("mod_manifest.json")); todo=json.load(open("_todo.json"))["needs_download"]
CACHE="cache"
def get(url):
    req=urllib.request.Request(url,headers={"User-Agent":"bg-orch","Accept":"application/vnd.github+json"})
    return urllib.request.urlopen(req,timeout=60)
def dl(url,dest):
    req=urllib.request.Request(url,headers={"User-Agent":"bg-orch"})
    with urllib.request.urlopen(req,timeout=180) as r, open(dest,"wb") as f:
        while True:
            c=r.read(65536)
            if not c: break
            f.write(c)
    return os.path.getsize(dest)
res={}
for mod in M["mods"]:
    mid=mod["id"]
    if mid not in todo: continue
    url=mod.get("url","")
    m=re.search(r"github\.com/([^/]+)/([^/]+)",url)
    if not m: res[mid]="skip (not github): "+url; continue
    owner,repo=m.group(1),m.group(2).replace(".git","")
    if os.path.exists(os.path.join(CACHE,mid+".zip")): res[mid]="already cached"; continue
    asset=None
    try:
        rel=json.load(get(f"https://api.github.com/repos/{owner}/{repo}/releases/latest"))
        for a in rel.get("assets",[]):
            if a["name"].lower().endswith(".zip"): asset=a["browser_download_url"]; break
    except Exception as e:
        pass
    if not asset:
        # fallback: source zipball of default branch
        for br in ("master","main"):
            asset=f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/{br}"
            try:
                sz=dl(asset, os.path.join(CACHE,mid+".zip")); res[mid]=f"zipball {br} {sz//1024}KB"; asset="DONE"; break
            except Exception as e:
                res[mid]="fail zipball "+str(e); asset=None
        continue
    try:
        sz=dl(asset, os.path.join(CACHE,mid+".zip")); res[mid]=f"release {sz//1024}KB"
    except Exception as e:
        res[mid]="fail release "+str(e)
for k,v in res.items(): print("  %-20s %s"%(k,v))
