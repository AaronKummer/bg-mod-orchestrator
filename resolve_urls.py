"""
Resolve GitHub release page URLs to actual downloadable asset URLs.
Uses the gh CLI to query the GitHub API.
"""

import json
import subprocess
import sys
import os

def get_latest_release_asset(repo_url: str, mod_id: str) -> dict:
    """Given a GitHub releases URL, find the latest release's zip/tar asset."""
    # Extract owner/repo from URL
    # https://github.com/Argent77/A7-DlcMerger/releases -> Argent77/A7-DlcMerger
    parts = repo_url.replace("https://github.com/", "").replace("/releases", "").strip("/")
    if not parts or "/" not in parts:
        return {"mod_id": mod_id, "error": f"Not a GitHub URL: {repo_url}"}

    owner_repo = parts

    try:
        result = subprocess.run(
            ["gh", "release", "view", "--repo", owner_repo,
             "--json", "tagName,assets,name"],
            capture_output=True, text=True, timeout=30
        )

        if result.returncode != 0:
            return {"mod_id": mod_id, "repo": owner_repo, "error": result.stderr.strip()}

        data = json.loads(result.stdout)
        tag = data.get("tagName", "unknown")
        name = data.get("name", "unknown")
        assets = data.get("assets", [])

        # Find the best asset
        # Priority: win-64bit .zip > win .zip > any .zip > .tar.gz > .7z
        # BG mods are cross-platform (tp2/d/baf are universal) so any zip works,
        # but prefer Windows assets for the bundled setup exe
        best = None
        win64 = None
        win_any = None
        any_zip = None
        for asset in assets:
            aname = asset.get("name", "").lower()
            if "win" in aname and "64" in aname and aname.endswith(".zip"):
                win64 = asset
            elif "win" in aname and aname.endswith(".zip"):
                win_any = asset
            elif aname.endswith(".zip") and "lin" not in aname and "mac" not in aname:
                any_zip = asset
            elif aname.endswith(".zip"):
                if not any_zip:
                    any_zip = asset
            elif aname.endswith(".tar.gz") or aname.endswith(".tgz"):
                if not best:
                    best = asset
            elif aname.endswith(".7z"):
                if not best:
                    best = asset

        # Pick best in priority order
        best = win64 or win_any or any_zip or best

        # If no archive found, try the first asset
        if not best and assets:
            best = assets[0]

        if best:
            return {
                "mod_id": mod_id,
                "repo": owner_repo,
                "tag": tag,
                "release_name": name,
                "asset_name": best.get("name"),
                "download_url": best.get("url"),
                "size": best.get("size", 0)
            }
        else:
            return {
                "mod_id": mod_id,
                "repo": owner_repo,
                "tag": tag,
                "error": "No downloadable assets found"
            }

    except subprocess.TimeoutExpired:
        return {"mod_id": mod_id, "repo": owner_repo, "error": "Timeout"}
    except Exception as e:
        return {"mod_id": mod_id, "repo": owner_repo, "error": str(e)}


def main():
    manifest_path = os.path.join(os.path.dirname(__file__), "mod_manifest.json")

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    results = []
    resolved = {}

    for mod in manifest["mods"]:
        mod_id = mod["id"]
        url = mod.get("url", "")

        if "github.com" not in url:
            print(f"  [{mod_id}] Skipping non-GitHub URL: {url}")
            results.append({"mod_id": mod_id, "error": "Not a GitHub URL", "url": url})
            continue

        print(f"  [{mod_id}] Resolving {url} ...", end=" ", flush=True)
        info = get_latest_release_asset(url, mod_id)

        if "error" in info:
            print(f"ERROR: {info['error']}")
        else:
            print(f"OK -> {info['asset_name']} ({info['tag']})")
            resolved[mod_id] = info["download_url"]

        results.append(info)

    # Save resolved URLs
    output_path = os.path.join(os.path.dirname(__file__), "resolved_urls.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print(f"\nResolved {len(resolved)}/{len(manifest['mods'])} mods")
    print(f"Results saved to: {output_path}")

    return results


if __name__ == "__main__":
    main()
