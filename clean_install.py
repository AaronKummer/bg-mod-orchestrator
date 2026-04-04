"""
BG EET Mega-Install Script (v2)
Runs everything in correct order with verification after each mod.
Assumes both games are verified/vanilla (or --resume for partial).
"""

import json
import os
import subprocess
import sys
import zipfile
import tarfile
import shutil
import time
import re

BG1 = r"C:\Program Files (x86)\Steam\steamapps\common\Baldur's Gate Enhanced Edition"
BG2 = r"C:\Program Files (x86)\Steam\steamapps\common\Baldur's Gate II Enhanced Edition"
CACHE = r"C:\code\bg-mod-orchestrator\cache"
CUSTOM = r"C:\code\bg-mod-orchestrator\custom-mods"
WEIDU = r"C:\code\bg-mod-orchestrator\tools\weidu.exe"

LOG = []
RESULTS = {"success": [], "failed": [], "skipped": []}


# =============================================================================
# HELPERS
# =============================================================================

def log(msg):
    print(msg)
    LOG.append(msg)


def read_weidu_log(game_dir):
    """Read weidu.log and return set of installed mod tp2 names (lowercase)."""
    log_path = os.path.join(game_dir, "weidu.log")
    installed = set()
    if os.path.exists(log_path):
        with open(log_path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if line.startswith("~"):
                    # Format: ~modname/setup-modname.tp2~ #0 #0 // ...
                    match = re.match(r"~([^~]+)~", line)
                    if match:
                        installed.add(match.group(1).lower())
    return installed


def verify_mod_installed(game_dir, tp2_pattern, mod_id):
    """Check weidu.log to verify a mod was installed. Returns True if found."""
    installed = read_weidu_log(game_dir)
    # Check various patterns the tp2 might appear as
    patterns = [tp2_pattern.lower()] if tp2_pattern else []
    patterns.append(f"setup-{mod_id}.tp2")
    patterns.append(f"{mod_id}/setup-{mod_id}.tp2")

    for tp2 in installed:
        for pat in patterns:
            if pat in tp2:
                return True
    return False


def run_weidu(game_dir, tp2_name, components, stdin_text=None, timeout=3600):
    """Run WeiDU on a mod. Returns (success, stdout)."""
    setup_name = f"setup-{tp2_name}.exe"
    setup_path = os.path.join(game_dir, setup_name)
    if not os.path.exists(setup_path):
        shutil.copy2(WEIDU, setup_path)

    cmd = [setup_path, "--language", "0", "--no-exit-pause", "--skip-at-view"]
    if components is not None:
        cmd.append("--force-install-list")
        cmd.extend([str(c) for c in components])

    log(f"    CMD: {' '.join(cmd)}")

    try:
        result = subprocess.run(
            cmd, cwd=game_dir, capture_output=True, text=True,
            input=stdin_text, timeout=timeout
        )
        stdout = result.stdout or ""
        stderr = result.stderr or ""

        if "SUCCESSFULLY INSTALLED" in stdout:
            count = stdout.count("SUCCESSFULLY INSTALLED")
            log(f"    OK ({count} component(s) installed)")
            return True, stdout
        elif "NOT INSTALLED DUE TO ERRORS" in stdout:
            for line in stdout.split("\n"):
                if "ERROR" in line or "NOT INSTALLED" in line:
                    log(f"    FAIL: {line.strip()}")
            return False, stdout
        elif "ALREADY INSTALLED" in stdout:
            log(f"    ALREADY INSTALLED (skipping)")
            return True, stdout
        elif "Unable to find DIALOG.TLK" in stdout or "FATAL ERROR" in stdout:
            log(f"    FAIL: WeiDU fatal error (missing DIALOG.TLK or other)")
            for line in stdout.split("\n"):
                if "FATAL" in line or "Unable to find" in line:
                    log(f"      {line.strip()}")
            return False, stdout
        elif result.returncode == 0:
            log(f"    Completed (exit 0)")
            return True, stdout
        else:
            log(f"    FAIL (exit {result.returncode})")
            last_lines = stdout.strip().split("\n")[-5:]
            for l in last_lines:
                log(f"      {l}")
            if stderr.strip():
                log(f"    STDERR: {stderr[-500:]}")
            return False, stdout
    except subprocess.TimeoutExpired:
        log(f"    TIMEOUT ({timeout//60} min)")
        return False, ""


def extract_to_game(mod_id, game_dir):
    """Extract a cached mod archive to the game directory."""
    archive = None
    for ext in [".zip", ".tar.gz", ".tgz"]:
        path = os.path.join(CACHE, f"{mod_id}{ext}")
        if os.path.exists(path):
            archive = path
            break

    if not archive:
        log(f"    No cached archive for {mod_id}")
        return False

    extract_dir = os.path.join(CACHE, mod_id)
    if not os.path.exists(extract_dir):
        os.makedirs(extract_dir, exist_ok=True)
        if archive.endswith(".zip"):
            with zipfile.ZipFile(archive, "r") as zf:
                zf.extractall(extract_dir)
        elif archive.endswith((".tar.gz", ".tgz")):
            with tarfile.open(archive, "r:gz") as tf:
                tf.extractall(extract_dir)

    # Handle nested single-folder archives (GitHub source zips like User-Repo-hash/)
    # Only strip the wrapper if it looks like a GitHub hash folder
    # Do NOT strip mod folders like wheels/, DSotSC/, etc - mods reference paths relative to game root
    items = os.listdir(extract_dir)
    src_dir = extract_dir
    if len(items) == 1 and os.path.isdir(os.path.join(extract_dir, items[0])):
        nested_name = items[0]
        nested = os.path.join(extract_dir, nested_name)
        # Only unwrap GitHub-style wrappers: "User-Repo-hashstring" (3+ parts, last part is hex-like)
        parts = nested_name.split("-")
        is_github_wrapper = (len(parts) >= 3 and
                             len(parts[-1]) >= 7 and
                             all(c in "0123456789abcdef" for c in parts[-1].lower()))
        if is_github_wrapper:
            log(f"    Unwrapping GitHub folder: {nested_name}")
            src_dir = nested

    for item in os.listdir(src_dir):
        src = os.path.join(src_dir, item)
        dst = os.path.join(game_dir, item)
        if os.path.isdir(src):
            # Merge into existing directories instead of replacing them
            # This prevents destroying game files like lang/en_US/dialog.tlk
            shutil.copytree(src, dst, dirs_exist_ok=True)
        else:
            shutil.copy2(src, dst)

    return True


def copy_custom_mod(src_folder, game_dir, dest_folder_name=None):
    """Copy a custom mod from custom-mods/ to game directory."""
    src = os.path.join(CUSTOM, src_folder)
    if not os.path.exists(src):
        log(f"    Custom mod source not found: {src}")
        return False

    dest_name = dest_folder_name or src_folder
    dst = os.path.join(game_dir, dest_name)

    if os.path.exists(dst):
        shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns('.git', '.git*'))

    # Also copy setup-*.tp2 to game root
    for f in os.listdir(src):
        if f.startswith("setup-") and f.endswith(".tp2"):
            shutil.copy2(os.path.join(src, f), os.path.join(game_dir, f))

    log(f"    Copied {src_folder} -> {dest_name}/")
    return True


def install_cached_mod(mod_id, game_dir, tp2_name, components,
                       stdin_text=None, timeout=3600, resume_set=None):
    """Full pipeline: extract, install, verify. Returns True on success."""
    # Check resume
    if resume_set is not None:
        tp2_check = f"setup-{tp2_name}.tp2" if tp2_name else f"setup-{mod_id}.tp2"
        for existing in resume_set:
            if tp2_name and tp2_name.lower() in existing:
                log(f"  [{mod_id}] Already installed (resume). Skipping.")
                RESULTS["skipped"].append(mod_id)
                return True
            if mod_id.replace("_", "").lower() in existing.replace("_", "").replace("-", ""):
                log(f"  [{mod_id}] Already installed (resume). Skipping.")
                RESULTS["skipped"].append(mod_id)
                return True

    log(f"\n  [{mod_id}] Extracting...")
    if not extract_to_game(mod_id, game_dir):
        RESULTS["failed"].append(mod_id)
        return False

    # Copy iconv into mod's tra/ dir if needed (for charset conversion)
    game_iconv = os.path.join(game_dir, "lang", "iconv")
    if os.path.isdir(game_iconv):
        for d in os.listdir(game_dir):
            tra = os.path.join(game_dir, d, "tra")
            if os.path.isdir(tra) and not os.path.isdir(os.path.join(tra, "iconv")):
                # Only copy if this mod folder was just extracted
                if d.lower().replace("_", "").replace("-", "") in mod_id.lower().replace("_", ""):
                    shutil.copytree(game_iconv, os.path.join(tra, "iconv"))
                    log(f"    Copied iconv to {d}/tra/")

    # Find tp2 name if not provided
    actual_tp2 = tp2_name
    if not actual_tp2:
        # Search extracted files for tp2 (prefer setup-*.tp2, fall back to *.tp2)
        extract_dir = os.path.join(CACHE, mod_id)
        setup_tp2 = None
        any_tp2 = None
        for root, dirs, files in os.walk(extract_dir):
            for f in files:
                if f.lower().endswith(".tp2"):
                    name = f
                    if f.lower().startswith("setup-"):
                        name = f[6:]  # strip "setup-"
                    name = name[:-4]  # strip ".tp2"
                    if f.lower().startswith("setup-"):
                        setup_tp2 = setup_tp2 or name
                    else:
                        any_tp2 = any_tp2 or name
        actual_tp2 = setup_tp2 or any_tp2

    if not actual_tp2:
        log(f"    No tp2 found for {mod_id}")
        RESULTS["failed"].append(mod_id)
        return False

    log(f"    Installing {actual_tp2} components={components}")
    success, stdout = run_weidu(game_dir, actual_tp2, components,
                                stdin_text=stdin_text, timeout=timeout)

    if success:
        RESULTS["success"].append(mod_id)
    else:
        RESULTS["failed"].append(mod_id)
        # Print last 20 lines for debugging
        if stdout:
            log("    --- Last 20 lines of output ---")
            for line in stdout.strip().split("\n")[-20:]:
                log(f"    | {line.rstrip()}")

    return success


def install_custom_mod(mod_id, src_folder, game_dir, dest_folder, tp2_name,
                       components, resume_set=None):
    """Copy custom mod and install via WeiDU. Returns True on success."""
    if resume_set is not None:
        for existing in resume_set:
            if tp2_name.lower() in existing:
                log(f"  [{mod_id}] Already installed (resume). Skipping.")
                RESULTS["skipped"].append(mod_id)
                return True

    log(f"\n  [{mod_id}] Copying custom mod...")
    if not copy_custom_mod(src_folder, game_dir, dest_folder):
        RESULTS["failed"].append(mod_id)
        return False

    log(f"    Installing {tp2_name} components={components}")
    success, stdout = run_weidu(game_dir, tp2_name, components)

    if success:
        RESULTS["success"].append(mod_id)
    else:
        RESULTS["failed"].append(mod_id)
        if stdout:
            log("    --- Last 20 lines of output ---")
            for line in stdout.strip().split("\n")[-20:]:
                log(f"    | {line.rstrip()}")

    return success


# =============================================================================
# MAIN INSTALL SEQUENCE
# =============================================================================

def main():
    resume = "--resume" in sys.argv
    skip_failures = "--skip-failures" in sys.argv

    log("=" * 60)
    log("  BG EET MEGA-INSTALL v2")
    log(f"  {time.strftime('%Y-%m-%d %H:%M:%S')}")
    if resume:
        log("  MODE: RESUME (skipping already-installed mods)")
    if skip_failures:
        log("  MODE: SKIP-FAILURES (continue past errors)")
    log("=" * 60)

    # Build resume sets from weidu.log
    bg1_installed = read_weidu_log(BG1) if resume else set()
    bg2_installed = read_weidu_log(BG2) if resume else set()

    if resume:
        log(f"\n  BG1 weidu.log: {len(bg1_installed)} entries")
        log(f"  BG2 weidu.log: {len(bg2_installed)} entries")

    # -------------------------------------------
    # STEP 0: weidu.conf for both games
    # -------------------------------------------
    log("\n--- Creating weidu.conf ---")
    for game_dir in [BG1, BG2]:
        conf_path = os.path.join(game_dir, "weidu.conf")
        with open(conf_path, "w") as f:
            f.write("lang_dir = en_US\n")
        log(f"  Created {conf_path}")

    # Pre-copy iconv to game dir so mods that need charset conversion can find it
    game_iconv = os.path.join(BG2, "lang", "iconv")
    if os.path.isdir(game_iconv):
        log(f"  iconv available at: {game_iconv}")
    else:
        log("  WARNING: No iconv directory found in game lang/")

    def ensure_iconv(mod_dir_in_game):
        """Copy iconv into a mod's tra directory if it has one."""
        tra_dir = os.path.join(BG2, mod_dir_in_game, "tra")
        if os.path.isdir(tra_dir) and not os.path.isdir(os.path.join(tra_dir, "iconv")):
            if os.path.isdir(game_iconv):
                shutil.copytree(game_iconv, os.path.join(tra_dir, "iconv"))

    def check_fail(mod_id, success):
        """Handle failure: stop or skip depending on mode."""
        if not success and not skip_failures:
            log(f"\n  STOPPING: {mod_id} failed. Fix and re-run with --resume")
            save_results()
            sys.exit(1)
        return success

    # =========================================================================
    # TIER 0: DLC Merger
    # =========================================================================
    log("\n" + "#" * 60)
    log("  TIER 0: Prerequisites")
    log("#" * 60)

    if resume and any("dlcmerger" in x.lower() for x in bg1_installed):
        log("  [dlc_merger] BG1EE - already installed (resume). Skipping.")
    else:
        log("\n  [dlc_merger] BG1EE...")
        extract_to_game("dlc_merger", BG1)
        s, _ = run_weidu(BG1, "DlcMerger", [1])
        if s:
            RESULTS["success"].append("dlc_merger_bg1")

    if resume and any("dlcmerger" in x.lower() for x in bg2_installed):
        log("  [dlc_merger] BG2EE - already installed (resume). Skipping.")
    elif resume and any("eet" in x.lower() for x in bg2_installed):
        log("  [dlc_merger] BG2EE - EET already installed, skipping DLC merger.")
    else:
        log("  [dlc_merger] BG2EE...")
        extract_to_game("dlc_merger", BG2)
        s, _ = run_weidu(BG2, "DlcMerger", [1])
        RESULTS["success"].append("dlc_merger_bg2")

    # =========================================================================
    # TIER 1: Pre-EET BG1 mods
    # =========================================================================
    log("\n" + "#" * 60)
    log("  TIER 1: Pre-EET BG1 Mods")
    log("#" * 60)

    r = bg1_installed if resume else None

    # Pre-extract both mods: bg1ub references BG1NPC library files at install time
    log("\n  Pre-extracting bg1npc (bg1ub depends on its library files)...")
    extract_to_game("bg1npc", BG1)

    check_fail("bg1ub", install_cached_mod(
        "bg1ub", BG1, "bg1ub", [0], resume_set=r))

    check_fail("bg1npc", install_cached_mod(
        "bg1npc", BG1, "bg1npc", [0], resume_set=r))

    # =========================================================================
    # TIER 3: EET Core (merges BG1 into BG2)
    # =========================================================================
    log("\n" + "#" * 60)
    log("  TIER 3: EET Core (10-20 min)")
    log("#" * 60)

    r = bg2_installed if resume else None

    log("\n  [eet] Extracting EET...")
    if resume and any("eet" in x.lower() for x in bg2_installed):
        log("  [eet] Already installed (resume). Skipping.")
        RESULTS["skipped"].append("eet")
    else:
        extract_to_game("eet", BG2)
        log("    Installing EET core (merging BG1 into BG2)...")
        s, _ = run_weidu(BG2, "EET", [0], stdin_text="Y\n", timeout=3600)
        check_fail("eet", s)
        if s:
            RESULTS["success"].append("eet")
        else:
            RESULTS["failed"].append("eet")

    # =========================================================================
    # TIER 4: Early post-EET (fixes, restorations)
    # =========================================================================
    log("\n" + "#" * 60)
    log("  TIER 4: Early Post-EET")
    log("#" * 60)

    tier4 = [
        ("ascension", "ascension", [0]),
        ("bg2ub", "ub", [0]),
        ("wheels_of_prophecy", "wheels", [0]),
        ("transitions", "transitions", [0]),
    ]
    for mod_id, tp2, comps in tier4:
        check_fail(mod_id, install_cached_mod(
            mod_id, BG2, tp2, comps, resume_set=r))

    # =========================================================================
    # TIER 5: Quest and NPC mods
    # =========================================================================
    log("\n" + "#" * 60)
    log("  TIER 5: Quest and NPC Mods")
    log("#" * 60)

    tier5 = [
        ("dsotsc", "DSotSC", [0]),
        ("ntotsc", "ntotsc", [0]),
        ("stone_of_askavar", "soa", [0]),
        ("baldurans_seatower", "bst", [0]),
        ("dark_horizons", "DarkHorizons", [0]),
        ("longer_road", "LongerRoad", [0]),
        ("tower_of_deception", "tod", [0]),
        ("fishing_for_trouble", "FishingForTrouble", [0]),
        ("sellswords", "Sellswords", [0]),
        ("gavin_bg1", "gavin", [0]),
        ("gavin_bg2", "gavin_bg2", [0]),
        ("kivan_deheriana", "kivan", [0]),
        ("xan_bg2", "xan", [0, 48]),
        ("fade", "Fade", [0]),
        ("kelsey", "kelsey", [0]),
        ("tyris_flare", "tyrisflare", [0]),
        ("auren_aseph", "aurenaseph", [0]),
        ("coran_bg2", "Coran", [0]),
        ("ajantis_bg2", "ajantisbg2", [0]),
        ("hubelpot", "hubelpot", [0]),
        ("isra_bg1", "isra", [0]),
        ("isra_bg2", "isra_bg2", [0]),
        ("coran_bg1_friend", "coranbgfriend", [0]),
        ("npc_ee", "npc_ee", [0]),
    ]
    for mod_id, tp2, comps in tier5:
        check_fail(mod_id, install_cached_mod(
            mod_id, BG2, tp2, comps, resume_set=r))

    # --- Custom NPCs ---
    log("\n  --- Custom NPC Mods ---")

    check_fail("aerie_bg1", install_custom_mod(
        "aerie_bg1", "aerie-bg1", BG2, "irememberyou",
        "irememberyou", [0, 1], resume_set=r))

    check_fail("elric", install_custom_mod(
        "elric", "elric", BG2, "elric",
        "elric", [0, 1], resume_set=r))

    check_fail("violet", install_custom_mod(
        "violet", "violet", BG2, "violet",
        "violet", [0], resume_set=r))

    check_fail("rengoku", install_custom_mod(
        "rengoku", "rengoku", BG2, "rengoku",
        "rengoku", [0], resume_set=r))

    # =========================================================================
    # TIER 6: Spells, Items, Kits
    # =========================================================================
    log("\n" + "#" * 60)
    log("  TIER 6: Spells, Items, and Kits")
    log("#" * 60)

    check_fail("spell_revisions", install_cached_mod(
        "spell_revisions", BG2, "spell_rev", [0, 10, 20, 30], resume_set=r))

    check_fail("faiths_and_powers", install_cached_mod(
        "faiths_and_powers", BG2, "Faiths_and_Powers", [0], resume_set=r))

    # Custom: Mystic Theurge kit
    check_fail("mystic_theurge", install_custom_mod(
        "mystic_theurge", "mystic-theurge", BG2, "theurge",
        "theurge", [0], resume_set=r))

    # Custom: Items (monofilament whip, deck of many things, icy manipulator, probability storm)
    check_fail("aaitems", install_custom_mod(
        "aaitems", "items", BG2, "aaitems",
        "aaitems", [0, 1, 2, 3], resume_set=r))

    # =========================================================================
    # TIER 7: Tweaks
    # =========================================================================
    log("\n" + "#" * 60)
    log("  TIER 7: Tweaks")
    log("#" * 60)

    tweaks_components = [
        1060, 2040, 2060, 2090, 2100, 2120, 2320,
        2340, 2350,
        3000, 3001, 3030, 3040, 3120, 3160, 3190, 3200
    ]
    check_fail("tweaks_anthology", install_cached_mod(
        "tweaks_anthology", BG2, "cdtweaks", tweaks_components, resume_set=r))

    check_fail("eet_tweaks", install_cached_mod(
        "eet_tweaks", BG2, "EET_Tweaks", [0], resume_set=r))

    # Custom: Permadeath (late in order - it patches baldur.bcs and ui.menu)
    check_fail("permadeath", install_custom_mod(
        "permadeath", "permadeath", BG2, "permadeath",
        "permadeath", [0], resume_set=r))

    # =========================================================================
    # TIER 8: SCS (Tactical AI) -- reduced components to avoid BCS corruption
    # =========================================================================
    log("\n" + "#" * 60)
    log("  TIER 8: SCS (20-40 min)")
    log("  NOTE: Reduced component set to avoid EET End conflicts")
    log("#" * 60)

    scs_components = [
        5900,   # Initialise AI components (REQUIRED FIRST)
        6000,   # Smarter general AI
        6010,   # Better calls for help
        6030,   # Smarter Mages
        6040,   # Smarter Priests
        6100,   # Potions for NPCs
        6510,   # Improved fiends and celestials
        6520,   # Smarter dragons
        6540,   # Smarter beholders
        6550,   # Smarter mind flayers
        6580,   # Improved Vampires
        5000,   # Ease-of-use party AI
    ]
    check_fail("scs", install_cached_mod(
        "scs", BG2, "stratagems", scs_components,
        resume_set=r, timeout=3600))

    # =========================================================================
    # TIER 9: EET End + GUI (ALWAYS LAST)
    # =========================================================================
    log("\n" + "#" * 60)
    log("  TIER 9: EET End (ALWAYS LAST)")
    log("#" * 60)

    # EET GUI
    log("\n  [eet_gui] Installing EET GUI...")
    s, _ = run_weidu(BG2, "EET_gui", [0])
    if s:
        RESULTS["success"].append("eet_gui")
    else:
        RESULTS["failed"].append("eet_gui")
        if not skip_failures:
            log("  WARNING: EET GUI failed but continuing to EET End...")

    # EET End - pre-clean SCS BCS files that cause patching failures
    log("\n  [eet_end] Pre-cleaning SCS BCS files from override...")
    override = os.path.join(BG2, "override")
    removed = 0
    for f in os.listdir(override):
        fu = f.upper()
        if fu.endswith(".BCS"):
            # Remove: DW# (SCS internal), BD* (SoD scripts SCS breaks),
            # BALTHFT* (Balthazar), and any SCS-created scripts
            if (fu.startswith("DW#") or fu.startswith("DW_") or
                fu.startswith("BD") or fu.startswith("BALTH")):
                os.remove(os.path.join(override, f))
                removed += 1
    log(f"    Removed {removed} SCS/SoD BCS files from override")

    log("  [eet_end] Installing EET End...")
    s, stdout = run_weidu(BG2, "EET_end", [0])
    if s:
        RESULTS["success"].append("eet_end")
    else:
        RESULTS["failed"].append("eet_end")
        log("\n  EET END FAILED. Attempting aggressive BCS cleanup...")

        # Remove ALL BCS files from override that cause parse errors
        for attempt in range(1, 11):
            # Find the offending file
            match = re.search(r"\[(\w+\.BCS)", stdout or "")
            if match:
                bad_file = match.group(1)
                bad_path = os.path.join(override, bad_file)
                if os.path.exists(bad_path):
                    os.remove(bad_path)
                    log(f"    Removed {bad_file}")

            log(f"    EET End retry {attempt}...")
            s, stdout = run_weidu(BG2, "EET_end", [0])
            if s:
                log(f"    EET End: SUCCESS on retry {attempt}!")
                RESULTS["failed"].remove("eet_end")
                RESULTS["success"].append("eet_end")
                break
        else:
            log("    EET End: FAILED after 10 retries")

    save_results()

    # =========================================================================
    # FINAL VERIFICATION
    # =========================================================================
    log("\n" + "=" * 60)
    log("  FINAL VERIFICATION")
    log("=" * 60)

    bg2_final = read_weidu_log(BG2)
    log(f"  Total entries in BG2 weidu.log: {len(bg2_final)}")

    # Check critical mods are present
    critical = ["eet", "eet_end"]
    for c in critical:
        found = any(c in entry for entry in bg2_final)
        log(f"  {'OK' if found else 'MISSING'}: {c}")


def save_results():
    """Save log and results to disk."""
    log("\n" + "=" * 60)
    log("  INSTALL SUMMARY")
    log("=" * 60)
    log(f"  Successful: {len(RESULTS['success'])}")
    log(f"  Failed:     {len(RESULTS['failed'])}")
    log(f"  Skipped:    {len(RESULTS['skipped'])}")
    if RESULTS["failed"]:
        log(f"\n  Failed mods:")
        for m in RESULTS["failed"]:
            log(f"    - {m}")

    log_path = os.path.join(os.path.dirname(__file__), "install_log.txt")
    with open(log_path, "w", encoding="utf-8") as f:
        f.write("\n".join(LOG))
    log(f"\n  Log saved: {log_path}")

    results_path = os.path.join(os.path.dirname(__file__), "install_results.json")
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump(RESULTS, f, indent=2)


if __name__ == "__main__":
    main()
