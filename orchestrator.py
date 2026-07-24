"""
BG EET Mod Orchestrator
-----------------------
Automates downloading and installing Baldur's Gate EET mega-mod setups.
Handles install order, WeiDU automation, and component selection.
"""

import json
import os
import subprocess
import sys
import shutil
import zipfile
import tarfile
import logging
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime


def setup_logging(log_dir: str) -> logging.Logger:
    os.makedirs(log_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(log_dir, f"install_{timestamp}.log")

    logger = logging.getLogger("bg_orchestrator")
    logger.setLevel(logging.DEBUG)

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)

    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


def load_config(config_path: str) -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_manifest(manifest_path: str) -> dict:
    with open(manifest_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_selections(selections_path: str) -> dict:
    """Load previously saved component selections."""
    if os.path.exists(selections_path):
        with open(selections_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_selections(selections_path: str, selections: dict):
    """Save component selections for reproducibility."""
    with open(selections_path, "w", encoding="utf-8") as f:
        json.dump(selections, f, indent=2)


def download_mod(url: str, cache_dir: str, mod_id: str, logger: logging.Logger) -> str:
    """Download a mod archive to the cache directory. Returns path to downloaded file."""
    os.makedirs(cache_dir, exist_ok=True)
    cached_files = list(Path(cache_dir).glob(f"{mod_id}.*"))
    if cached_files:
        logger.info(f"  Using cached: {cached_files[0].name}")
        return str(cached_files[0])

    logger.info(f"  Downloading from: {url}")

    # For GitHub releases, we need to resolve the actual download URL
    # This is a placeholder - actual URLs will be filled in during interview
    if not url.startswith("http"):
        logger.warning(f"  No valid URL for {mod_id}, skipping download")
        return ""

    try:
        filename = url.split("/")[-1]
        if not filename.endswith((".zip", ".tar.gz", ".7z", ".exe")):
            filename = f"{mod_id}.zip"
        dest = os.path.join(cache_dir, filename)

        req = urllib.request.Request(url, headers={"User-Agent": "BG-Mod-Orchestrator/1.0"})
        with urllib.request.urlopen(req) as response, open(dest, "wb") as out_file:
            total = response.headers.get("Content-Length")
            downloaded = 0
            block_size = 8192
            while True:
                chunk = response.read(block_size)
                if not chunk:
                    break
                out_file.write(chunk)
                downloaded += len(chunk)
                if total:
                    pct = (downloaded / int(total)) * 100
                    print(f"\r  Progress: {pct:.1f}%", end="", flush=True)
            print()

        logger.info(f"  Saved to: {dest}")
        return dest

    except urllib.error.URLError as e:
        logger.error(f"  Download failed: {e}")
        return ""


def extract_mod(archive_path: str, dest_dir: str, logger: logging.Logger) -> str:
    """Extract a mod archive to the game directory. Returns extracted folder path."""
    if not archive_path or not os.path.exists(archive_path):
        return ""

    logger.info(f"  Extracting: {os.path.basename(archive_path)}")

    def _is_wrapper(name):
        # GitHub zipball top dir looks like "Owner-Repo-<hexhash>"
        parts = name.rsplit("-", 1)
        return (len(parts) == 2 and len(parts[1]) >= 7
                and all(c in "0123456789abcdef" for c in parts[1].lower()))

    def _flatten(top_dir):
        # Move the contents of a GitHub-zipball wrapper up to dest_dir so mod
        # folders sit at the game root with their canonical names (EET/, etc.)
        if not _is_wrapper(top_dir):
            return
        top_path = os.path.join(dest_dir, top_dir)
        if not os.path.isdir(top_path):
            return
        for e in os.listdir(top_path):
            src = os.path.join(top_path, e)
            dst = os.path.join(dest_dir, e)
            if os.path.exists(dst):
                if os.path.isdir(dst):
                    shutil.rmtree(dst)
                else:
                    os.remove(dst)
            shutil.move(src, dst)
        try:
            os.rmdir(top_path)
        except OSError:
            pass
        logger.info(f"    flattened zipball wrapper: {top_dir}")

    try:
        if archive_path.endswith(".zip"):
            with zipfile.ZipFile(archive_path, "r") as zf:
                names = zf.namelist()
                top_dirs = set(n.split("/")[0] for n in names if "/" in n)
                zf.extractall(dest_dir)
                for td in top_dirs:
                    _flatten(td)
                if top_dirs:
                    return dest_dir

        elif archive_path.endswith((".tar.gz", ".tgz")):
            with tarfile.open(archive_path, "r:gz") as tf:
                names = tf.getnames()
                top_dirs = set(n.split("/")[0] for n in names if "/" in n)
                tf.extractall(dest_dir)
                for td in top_dirs:
                    _flatten(td)
                if top_dirs:
                    return dest_dir

    except Exception as e:
        logger.error(f"  Extraction failed: {e}")

    return dest_dir


def build_weidu_args(
    weidu_exe: str,
    tp2_path: str,
    components: list[int],
    game_dir: str,
    logger: logging.Logger,
) -> list[str]:
    """Build the WeiDU command line arguments."""
    # --language 0 prevents the interactive "Choose your language" prompt from hanging the install
    args = [weidu_exe, tp2_path, "--no-exit-pause", "--language", "0",
            "--log", f"setup-{Path(tp2_path).stem}.debug"]

    # Build component selection string
    # WeiDU expects answers via stdin or --force-install-list
    if components:
        args.append("--force-install-list")
        args.extend(str(c) for c in components)

    return args


def run_weidu(
    weidu_exe: str,
    tp2_path: str,
    components: list[int],
    game_dir: str,
    logger: logging.Logger,
) -> bool:
    """Run WeiDU to install a mod. Returns True on success."""
    args = build_weidu_args(weidu_exe, tp2_path, components, game_dir, logger)

    logger.info(f"  Running: {' '.join(args)}")
    logger.info(f"  Working dir: {game_dir}")

    try:
        result = subprocess.run(
            args,
            cwd=game_dir,
            capture_output=True,
            text=True,
            input="Y\n" * 300,  # auto-confirm prompts (e.g. EET's BG:EE path) instead of hanging/EOF
            timeout=10800,  # 3 hr timeout — SCS with many components can take an hour+
        )

        # WeiDU: 0 = clean success, 3 = installed WITH WARNINGS (still a successful install)
        if result.returncode in (0, 3):
            if result.returncode == 3:
                logger.info("  WeiDU completed (installed with warnings)")
            else:
                logger.info("  WeiDU completed successfully")
            return True
        else:
            logger.error(f"  WeiDU failed (exit code {result.returncode})")
            logger.error(f"  stdout: {result.stdout[-2000:] if result.stdout else 'empty'}")
            logger.error(f"  stderr: {result.stderr[-2000:] if result.stderr else 'empty'}")
            return False

    except subprocess.TimeoutExpired:
        logger.error("  WeiDU timed out after 30 minutes")
        return False
    except FileNotFoundError:
        logger.error(f"  WeiDU executable not found: {weidu_exe}")
        return False


def get_install_dir(mod: dict, config: dict) -> str:
    """Determine which game directory a mod should be installed to."""
    target = mod.get("install_to", "bg2ee")
    if target == "bg1ee":
        return config["bg1ee_dir"]
    return config["bg2ee_dir"]


def install_mod(mod: dict, config: dict, selections: dict, logger: logging.Logger) -> bool:
    """Full install pipeline for a single mod: download, extract, run WeiDU."""
    mod_id = mod["id"]
    logger.info(f"{'='*60}")
    logger.info(f"Installing: {mod['name']} ({mod_id})")
    logger.info(f"Tier: {mod['tier']}")
    logger.info(f"{'='*60}")

    if mod.get("install_type") == "tool":
        logger.info("  Tool mod - skip WeiDU install")
        return True

    # Resume support: skip mods already recorded in WeiDU.log (avoids re-running EET etc.)
    resume_dir = get_install_dir(mod, config)
    weidu_log = os.path.join(resume_dir, "WeiDU.log")
    tp2_name = os.path.basename(mod["tp2"]).upper()
    if os.path.exists(weidu_log):
        try:
            with open(weidu_log, encoding="utf-8", errors="ignore") as wl:
                if tp2_name in wl.read().upper():
                    logger.info("  Already installed (found in WeiDU.log) - skipping")
                    return True
        except Exception:
            pass

    # Use saved selections if available, otherwise use manifest defaults
    components = selections.get(mod_id, {}).get("components", mod.get("components", []))

    if not components and mod_id in selections and selections[mod_id].get("skip"):
        logger.info("  Skipped by user selection")
        return True

    # Download
    archive = download_mod(mod.get("url", ""), config["download_cache"], mod_id, logger)

    # Extract to appropriate game dir
    game_dir = get_install_dir(mod, config)
    if archive:
        extract_mod(archive, game_dir, logger)

    # Handle special case: DLC Merger on both directories (extract into EACH dir first)
    if mod.get("install_to") == "both":
        for target_dir in [config["bg1ee_dir"], config["bg2ee_dir"]]:
            if archive:
                extract_mod(archive, target_dir, logger)
            tp2 = os.path.join(target_dir, mod["tp2"])
            if os.path.exists(tp2):
                success = run_weidu(config["weidu_exe"], tp2, components, target_dir, logger)
                if not success:
                    return False
        return True

    # Run WeiDU
    tp2 = os.path.join(game_dir, mod["tp2"])
    return run_weidu(config["weidu_exe"], tp2, components, game_dir, logger)


def interview_mod(mod: dict) -> dict:
    """Interactive interview for a single mod's component selection."""
    print(f"\n{'='*60}")
    print(f"  {mod['name']}")
    print(f"  {mod['description']}")
    print(f"{'='*60}")

    if mod.get("notes"):
        print(f"  Note: {mod['notes']}")

    if mod.get("install_type") == "tool":
        print("  [Tool - will be set up automatically]")
        return {"components": [], "skip": False}

    # Ask if they want this mod at all
    choice = input(f"\n  Install {mod['name']}? (y/n/skip) [y]: ").strip().lower()
    if choice in ("n", "skip"):
        return {"components": [], "skip": True}

    component_names = mod.get("component_names", {})
    default_components = mod.get("components", [])

    if not component_names:
        # Simple mod with no sub-components to choose
        print(f"  -> Will install with components: {default_components}")
        return {"components": default_components, "skip": False}

    # Interview each component
    print("\n  Components:")
    selected = []
    for comp_id_str, comp_name in sorted(component_names.items(), key=lambda x: int(x[0])):
        comp_id = int(comp_id_str)
        default = "y" if comp_id in default_components or not default_components else "n"
        choice = input(f"    [{comp_id}] {comp_name}? (y/n) [{default}]: ").strip().lower()
        if choice == "" :
            choice = default
        if choice == "y":
            selected.append(comp_id)

    print(f"\n  Selected components: {selected}")
    return {"components": selected, "skip": False}


def run_interview(manifest: dict, selections_path: str):
    """Run the full mod interview process."""
    existing = load_selections(selections_path)
    selections = dict(existing)

    mods_by_tier = {}
    for mod in manifest["mods"]:
        tier = mod["tier"]
        if tier not in mods_by_tier:
            mods_by_tier[tier] = []
        mods_by_tier[tier].append(mod)

    print("\n" + "=" * 60)
    print("  BG EET MEGA-MOD INTERVIEW")
    print("  Let's build your mod list!")
    print("=" * 60)

    for tier_key in sorted(mods_by_tier.keys()):
        tier_name = manifest["tiers"].get(tier_key, tier_key)
        print(f"\n\n>>> TIER: {tier_name} <<<")

        for mod in mods_by_tier[tier_key]:
            if mod["id"] in selections:
                print(f"\n  [{mod['name']}] - already configured, skipping")
                continue
            result = interview_mod(mod)
            selections[mod["id"]] = result
            save_selections(selections_path, selections)
            print("  [Saved]")

    print("\n\nInterview complete! Selections saved.")
    print(f"Run with: python orchestrator.py install")


def run_install(manifest: dict, config: dict, selections: dict, logger: logging.Logger):
    """Execute the full install in tier order."""
    mods_by_tier = {}
    for mod in manifest["mods"]:
        tier = mod["tier"]
        if tier not in mods_by_tier:
            mods_by_tier[tier] = []
        mods_by_tier[tier].append(mod)

    results = {"success": [], "failed": [], "skipped": []}

    for tier_key in sorted(mods_by_tier.keys()):
        tier_name = manifest["tiers"].get(tier_key, tier_key)
        logger.info(f"\n\n{'#'*60}")
        logger.info(f"TIER: {tier_name}")
        logger.info(f"{'#'*60}")

        for mod in mods_by_tier[tier_key]:
            mod_id = mod["id"]

            if mod_id in selections and selections[mod_id].get("skip"):
                logger.info(f"Skipping: {mod['name']}")
                results["skipped"].append(mod_id)
                continue

            success = install_mod(mod, config, selections, logger)
            if success:
                results["success"].append(mod_id)
            else:
                results["failed"].append(mod_id)
                logger.error(f"FAILED: {mod['name']} - stopping install")
                print(f"\nInstall failed at: {mod['name']}")
                print("Fix the issue and re-run to continue from this point.")
                return results  # stop entirely (not just this tier) so failures don't cascade

    # Summary
    logger.info(f"\n\n{'='*60}")
    logger.info("INSTALL SUMMARY")
    logger.info(f"{'='*60}")
    logger.info(f"Successful: {len(results['success'])}")
    logger.info(f"Failed: {len(results['failed'])}")
    logger.info(f"Skipped: {len(results['skipped'])}")

    if results["failed"]:
        logger.info(f"Failed mods: {', '.join(results['failed'])}")

    return results


def validate_paths(config: dict) -> list[str]:
    """Check that required paths exist."""
    errors = []
    if not os.path.isdir(config["bg1ee_dir"]):
        errors.append(f"BG1EE directory not found: {config['bg1ee_dir']}")
    if not os.path.isdir(config["bg2ee_dir"]):
        errors.append(f"BG2EE directory not found: {config['bg2ee_dir']}")
    return errors


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(base_dir, "config.json")
    manifest_path = os.path.join(base_dir, "mod_manifest.json")
    selections_path = os.path.join(base_dir, "selections.json")

    config = load_config(config_path)
    manifest = load_manifest(manifest_path)

    # Validate
    errors = validate_paths(config)
    if errors:
        for e in errors:
            print(f"ERROR: {e}")
        sys.exit(1)

    if len(sys.argv) < 2:
        print("Usage:")
        print("  python orchestrator.py interview   - Interactive mod selection")
        print("  python orchestrator.py install      - Run the installation")
        print("  python orchestrator.py validate     - Check paths and config")
        print("  python orchestrator.py list         - Show current mod list and selections")
        sys.exit(0)

    command = sys.argv[1].lower()

    if command == "interview":
        run_interview(manifest, selections_path)

    elif command == "install":
        logger = setup_logging(config["log_dir"])
        selections = load_selections(selections_path)
        run_install(manifest, config, selections, logger)

    elif command == "validate":
        print("Paths OK" if not errors else f"Errors: {errors}")
        print(f"BG1EE: {config['bg1ee_dir']}")
        print(f"BG2EE: {config['bg2ee_dir']}")
        print(f"Mods in manifest: {len(manifest['mods'])}")

    elif command == "list":
        selections = load_selections(selections_path)
        for mod in manifest["mods"]:
            sel = selections.get(mod["id"], {})
            status = "SKIP" if sel.get("skip") else "READY" if sel else "UNCONFIGURED"
            comps = sel.get("components", mod.get("components", []))
            print(f"  [{status:>12}] {mod['tier']:20s} | {mod['name']:35s} | components: {comps}")

    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
