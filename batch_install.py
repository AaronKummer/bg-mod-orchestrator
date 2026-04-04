"""
Batch installer for BG EET mega-mod setup.
Downloads, extracts, and installs mods in tier order.
Uses resolved_urls.json for GitHub downloads.
"""

import json
import os
import subprocess
import sys
import zipfile
import tarfile
import shutil
import time

BG1EE = r"C:\Program Files (x86)\Steam\steamapps\common\Baldur's Gate Enhanced Edition"
BG2EE = r"C:\Program Files (x86)\Steam\steamapps\common\Baldur's Gate II Enhanced Edition"
CACHE = r"C:\code\bg-mod-orchestrator\cache"
TOOLS = r"C:\code\bg-mod-orchestrator\tools"
WEIDU = os.path.join(TOOLS, "weidu.exe")

os.makedirs(CACHE, exist_ok=True)


def download(url, dest):
    """Download a file using PowerShell (handles redirects properly)."""
    if os.path.exists(dest):
        print(f"    [cached] {os.path.basename(dest)}")
        return True
    print(f"    Downloading {os.path.basename(dest)}...")
    try:
        result = subprocess.run(
            ["powershell", "-Command",
             f"Invoke-WebRequest -Uri '{url}' -OutFile '{dest}'"],
            capture_output=True, text=True, timeout=300
        )
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            size_mb = os.path.getsize(dest) / (1024 * 1024)
            print(f"    Downloaded ({size_mb:.1f} MB)")
            return True
        else:
            print(f"    FAILED: file not created")
            return False
    except subprocess.TimeoutExpired:
        print(f"    FAILED: timeout")
        return False


def extract(archive_path, dest_dir):
    """Extract a zip or tar.gz archive."""
    print(f"    Extracting to {dest_dir}...")
    try:
        if archive_path.endswith(".zip"):
            with zipfile.ZipFile(archive_path, "r") as zf:
                zf.extractall(dest_dir)
        elif archive_path.endswith((".tar.gz", ".tgz")):
            with tarfile.open(archive_path, "r:gz") as tf:
                tf.extractall(dest_dir)
        return True
    except Exception as e:
        print(f"    EXTRACT FAILED: {e}")
        return False


def find_tp2(mod_dir):
    """Find the .tp2 file in a mod directory."""
    for root, dirs, files in os.walk(mod_dir):
        for f in files:
            if f.lower().endswith(".tp2") and f.lower().startswith("setup"):
                return os.path.join(root, f)
    # Fallback: any .tp2
    for root, dirs, files in os.walk(mod_dir):
        for f in files:
            if f.lower().endswith(".tp2"):
                return os.path.join(root, f)
    return None


def find_setup_exe(mod_dir):
    """Find setup-xxx.exe in a mod directory."""
    for f in os.listdir(mod_dir):
        if f.lower().startswith("setup-") and f.lower().endswith(".exe"):
            return os.path.join(mod_dir, f)
    return None


def copy_mod_to_game(extract_dir, game_dir):
    """Copy mod files from extract directory to game directory."""
    # Most mods extract to a subfolder. Copy contents to game dir.
    items = os.listdir(extract_dir)

    for item in items:
        src = os.path.join(extract_dir, item)
        dst = os.path.join(game_dir, item)
        if os.path.isdir(src):
            if os.path.exists(dst):
                shutil.rmtree(dst)
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)


def run_weidu(game_dir, tp2_name, components, mod_language=0):
    """Run WeiDU to install a mod."""
    # Copy weidu.exe to game dir as setup-modname.exe if needed
    setup_exe = os.path.join(game_dir, f"setup-{tp2_name.replace('.tp2', '')}.exe")
    if not os.path.exists(setup_exe):
        shutil.copy2(WEIDU, setup_exe)

    # Build command
    cmd = [
        setup_exe,
        f"--language", str(mod_language),
        "--no-exit-pause",
        "--skip-at-view",
    ]

    if components:
        cmd.append("--force-install-list")
        cmd.extend([str(c) for c in components])

    print(f"    Running: {os.path.basename(setup_exe)} components={components}")
    print(f"    Working dir: {game_dir}")

    try:
        result = subprocess.run(
            cmd,
            cwd=game_dir,
            capture_output=True,
            text=True,
            timeout=1800  # 30 min timeout
        )

        # Check for success
        stdout = result.stdout or ""
        if "SUCCESSFULLY INSTALLED" in stdout or "already installed" in stdout.lower():
            # Count successes
            successes = stdout.count("SUCCESSFULLY INSTALLED")
            print(f"    SUCCESS ({successes} component(s) installed)")
            return True
        elif "SKIPPING" in stdout and result.returncode == 0:
            print(f"    SKIPPED (already installed or not applicable)")
            return True
        elif result.returncode == 0:
            print(f"    Completed (exit code 0)")
            return True
        else:
            print(f"    FAILED (exit code {result.returncode})")
            # Print last few lines of output for debugging
            lines = stdout.strip().split("\n")
            for line in lines[-5:]:
                print(f"      {line}")
            return False

    except subprocess.TimeoutExpired:
        print(f"    TIMEOUT (30 min exceeded)")
        return False


def install_mod(mod_id, url, game_dir, tp2_hint, components, mod_language=0):
    """Full pipeline: download, extract, copy, install."""
    print(f"\n{'='*60}")
    print(f"  INSTALLING: {mod_id}")
    print(f"{'='*60}")

    # Download
    ext = ".zip" if ".zip" in url else ".tar.gz" if ".tar" in url else ".zip"
    archive = os.path.join(CACHE, f"{mod_id}{ext}")
    if not download(url, archive):
        return False

    # Extract
    extract_dir = os.path.join(CACHE, mod_id)
    if not os.path.exists(extract_dir):
        os.makedirs(extract_dir, exist_ok=True)
        if not extract(archive, extract_dir):
            return False
    else:
        print(f"    [cached] Already extracted")

    # Copy to game directory
    print(f"    Copying to {os.path.basename(game_dir)}...")
    copy_mod_to_game(extract_dir, game_dir)

    # Find the tp2 file
    tp2 = None
    if tp2_hint:
        # Try the hint first
        tp2_path = os.path.join(game_dir, tp2_hint)
        if os.path.exists(tp2_path):
            tp2 = os.path.basename(tp2_hint)

    if not tp2:
        # Search for it in the extracted mod
        tp2_full = find_tp2(extract_dir)
        if tp2_full:
            tp2 = os.path.basename(tp2_full).replace("setup-", "").replace(".tp2", "")

    if not tp2:
        print(f"    ERROR: Could not find .tp2 file")
        return False

    # Ensure tp2 name is just the mod name (WeiDU convention)
    tp2_name = tp2 if tp2.endswith(".tp2") else tp2 + ".tp2"

    return run_weidu(game_dir, tp2_name, components, mod_language)


def main():
    # Load resolved URLs
    urls_path = os.path.join(os.path.dirname(__file__), "resolved_urls.json")
    with open(urls_path, "r", encoding="utf-8") as f:
        resolved = json.load(f)

    url_map = {}
    for entry in resolved:
        if "download_url" in entry:
            url_map[entry["mod_id"]] = entry["download_url"]

    # Load manifest
    manifest_path = os.path.join(os.path.dirname(__file__), "mod_manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    # Sort mods by tier
    mods_by_tier = {}
    for mod in manifest["mods"]:
        tier = mod["tier"]
        if tier not in mods_by_tier:
            mods_by_tier[tier] = []
        mods_by_tier[tier].append(mod)

    results = {"success": [], "failed": [], "skipped": []}

    for tier_key in sorted(mods_by_tier.keys()):
        tier_name = manifest["tiers"].get(tier_key, tier_key)
        print(f"\n\n{'#'*60}")
        print(f"  TIER: {tier_name}")
        print(f"{'#'*60}")

        for mod in mods_by_tier[tier_key]:
            mod_id = mod["id"]

            # Skip tool-only entries
            if mod.get("install_type") == "tool":
                print(f"\n  [{mod_id}] Tool - skipping WeiDU install")
                results["skipped"].append(mod_id)
                continue

            # Skip DLC merger (already done)
            if mod_id == "dlc_merger":
                print(f"\n  [{mod_id}] Already installed - skipping")
                results["skipped"].append(mod_id)
                continue

            # Get download URL
            url = url_map.get(mod_id)
            if not url:
                print(f"\n  [{mod_id}] No download URL resolved - SKIPPING")
                results["skipped"].append(mod_id)
                continue

            # Determine target game directory
            install_to = mod.get("install_to", "bg2ee")
            if install_to == "bg1ee":
                game_dir = BG1EE
            else:
                game_dir = BG2EE

            # Get components
            components = mod.get("components", [0])

            # Install
            success = install_mod(
                mod_id, url, game_dir,
                mod.get("tp2", ""),
                components
            )

            if success:
                results["success"].append(mod_id)
            else:
                results["failed"].append(mod_id)
                print(f"\n  *** INSTALL FAILED: {mod['name']} ***")
                print(f"  *** Continuing to next mod... ***")

    # Summary
    print(f"\n\n{'='*60}")
    print(f"  INSTALL COMPLETE")
    print(f"{'='*60}")
    print(f"  Successful: {len(results['success'])}")
    print(f"  Failed:     {len(results['failed'])}")
    print(f"  Skipped:    {len(results['skipped'])}")
    if results["failed"]:
        print(f"\n  Failed mods:")
        for m in results["failed"]:
            print(f"    - {m}")

    # Save results
    results_path = os.path.join(os.path.dirname(__file__), "install_results.json")
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"\n  Results saved to: {results_path}")


if __name__ == "__main__":
    main()
