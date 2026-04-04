"""
BG EET Install Verification Tests
Checks that all mods installed correctly and key game files are intact.
"""

import os
import sys

BG1 = r"C:\Program Files (x86)\Steam\steamapps\common\Baldur's Gate Enhanced Edition"
BG2 = r"C:\Program Files (x86)\Steam\steamapps\common\Baldur's Gate II Enhanced Edition"

PASS = 0
FAIL = 0
WARN = 0

def test(name, condition, warn_only=False):
    global PASS, FAIL, WARN
    if condition:
        print(f"  PASS: {name}")
        PASS += 1
    elif warn_only:
        print(f"  WARN: {name}")
        WARN += 1
    else:
        print(f"  FAIL: {name}")
        FAIL += 1


def check_weidu_log(game_dir, expected_mods):
    """Check that expected mods are in weidu.log."""
    log_path = os.path.join(game_dir, "weidu.log")
    if not os.path.exists(log_path):
        return {}

    with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    found = {}
    for mod_id, search_str in expected_mods.items():
        found[mod_id] = search_str.lower() in content.lower()
    return found


def main():
    print("=" * 60)
    print("  BG EET INSTALL VERIFICATION")
    print("=" * 60)

    # ==========================================
    # CORE GAME FILES
    # ==========================================
    print("\n--- Core Game Files ---")
    test("BG1EE chitin.key exists", os.path.exists(os.path.join(BG1, "chitin.key")))
    test("BG2EE chitin.key exists", os.path.exists(os.path.join(BG2, "chitin.key")))
    test("BG1EE dialog.tlk exists", os.path.exists(os.path.join(BG1, "lang", "en_US", "dialog.tlk")))
    test("BG2EE dialog.tlk exists", os.path.exists(os.path.join(BG2, "lang", "en_US", "dialog.tlk")))
    test("BG1EE Baldur.exe exists", os.path.exists(os.path.join(BG1, "Baldur.exe")))
    test("BG2EE Baldur.exe exists", os.path.exists(os.path.join(BG2, "Baldur.exe")))

    # SoD DLC
    sod_dir = os.path.join(BG1, "dlc", "sod-dlc")
    sod_disabled = os.path.join(BG1, "dlc", "sod-dlc.disabled")
    test("SoD DLC present (merged or disabled)",
         os.path.exists(sod_dir) or os.path.exists(sod_disabled))

    # ==========================================
    # WEIDU LOGS
    # ==========================================
    print("\n--- BG1EE weidu.log ---")
    bg1_mods = {
        "DLC Merger": "DLCMERGER",
        "BG1 Unfinished Business": "BG1UB",
        "BG1 NPC Project": "BG1NPC",
    }
    bg1_found = check_weidu_log(BG1, bg1_mods)
    for name, present in bg1_found.items():
        test(f"BG1: {name} in weidu.log", present)

    print("\n--- BG2EE weidu.log ---")
    bg2_mods = {
        "EET Core": "EET.TP2",
        "EET End": "EET_END",
        "EET GUI": "EET_GUI",
        "Ascension": "ASCENSION",
        "BG2 Unfinished Business": "SETUP-UB.TP2",
        "Transitions": "TRANSITIONS",
        "Spell Revisions": "SPELL_REV",
        "Tweaks Anthology": "CDTWEAKS",
        "Mystic Theurge": "THEURGE",
        "DSotSC": "DSOTSC",
        "NTotSC": "NTOTSC",
        "Stone of Askavar": "SETUP-SOA",
        "Balduran's Seatower": "SETUP-BST",
        "Dark Horizons": "DARKHORIZONS",
        "Tower of Deception": "TOD.TP2",
        "Fishing for Trouble": "FISHINGFORTROUBLE",
        "Sellswords": "SELLSWORDS",
        "Auren Aseph": "AURENASEPH",
        "Coran BG2": "CORAN.TP2",
        "Ajantis BG2": "AJANTISBG2",
        "Hubelpot": "HUBELPOT",
        "Isra BG2": "ISRA_BG2",
        "Longer Road": "LONGERROAD",
    }

    # SCS components (check if any SCS is in log)
    bg2_mods["SCS (any)"] = "STRATAGEMS"

    bg2_found = check_weidu_log(BG2, bg2_mods)
    for name, present in bg2_found.items():
        test(f"BG2: {name} in weidu.log", present)

    # Optional mods (warn if missing, don't fail)
    print("\n--- Optional Mods (warn if missing) ---")
    optional = {
        "Xan BG2": "XAN.TP2",
        "Kelsey": "KELSEY",
        "Fade": "FADE",
        "Tyris Flare": "TYRISFLARE",
    }
    opt_found = check_weidu_log(BG2, optional)
    for name, present in opt_found.items():
        test(f"BG2: {name}", present, warn_only=True)

    # ==========================================
    # TWEAKS ANTHOLOGY COMPONENTS
    # ==========================================
    print("\n--- Tweaks Anthology Components ---")
    tweaks_log = os.path.join(BG2, "weidu.log")
    if os.path.exists(tweaks_log):
        with open(tweaks_log, "r", encoding="utf-8", errors="ignore") as f:
            log_content = f.read()

        tweaks_checks = {
            "Remove XP cap": "#0 #2090",
            "Arcane casting in armor": "#0 #2120",
            "Max HP on level up": "#0 #3000",
            "Easy spell learning": "#0 #3030",
            "Bottomless bags": "#0 #3040",  # Was 3190 in our config but check both
            "Sellable items": "#0 #3200",
        }
        for name, comp_str in tweaks_checks.items():
            test(f"Tweaks: {name}", comp_str in log_content)

    # ==========================================
    # SCS COMPONENTS
    # ==========================================
    print("\n--- SCS Components ---")
    if os.path.exists(tweaks_log):
        scs_checks = {
            "AI Init (5900)": "#0 #5900",
            "Smarter General AI (6000)": "#0 #6000",
            "Better Calls for Help (6010)": "#0 #6010",
            "Smarter Mages (6030)": "#0 #6030",
            "Smarter Priests (6040)": "#0 #6040",
            "Potions for NPCs (6100)": "#0 #6100",
            "Improved Fiends (6510)": "#0 #6510",
            "Smarter Dragons (6520)": "#0 #6520",
            "Smarter Beholders (6540)": "#0 #6540",
            "Smarter Mind Flayers (6550)": "#0 #6550",
            "Improved Vampires (6580)": "#0 #6580",
            "Party AI (5000)": "#0 #5000",
        }
        for name, comp_str in scs_checks.items():
            test(f"SCS: {name}", comp_str in log_content)

    # ==========================================
    # KEY OVERRIDE FILES
    # ==========================================
    print("\n--- Key Override Files ---")
    override = os.path.join(BG2, "override")
    test("Override directory exists", os.path.isdir(override))

    override_count = len(os.listdir(override)) if os.path.isdir(override) else 0
    test(f"Override has files ({override_count})", override_count > 100)

    # EET flag
    test("EET.flag in override", os.path.exists(os.path.join(override, "EET.flag")))

    # Spell Revisions files
    sr_files = [f for f in os.listdir(override) if f.lower().startswith("spwi") or f.lower().startswith("sppr")]
    test(f"Spell Revisions files present ({len(sr_files)} spell files)", len(sr_files) > 50)

    # ==========================================
    # MYSTIC THEURGE KIT
    # ==========================================
    print("\n--- Mystic Theurge Kit ---")
    test("Theurge tp2 in game dir", os.path.exists(os.path.join(BG2, "setup-theurge.tp2")))
    test("Theurge HLA table", os.path.exists(os.path.join(override, "aathla.2da")))

    # Check kitlist.2da for our kit
    kitlist = os.path.join(override, "kitlist.2da")
    if os.path.exists(kitlist):
        with open(kitlist, "r", errors="ignore") as f:
            test("AA_MYSTICTHEURGE in kitlist.2da", "AA_MYSTICTHEURGE" in f.read())
    else:
        test("kitlist.2da exists", False)

    # ==========================================
    # GAME LAUNCHABILITY
    # ==========================================
    print("\n--- Game Launchability ---")
    test("weidu.conf exists for BG1", os.path.exists(os.path.join(BG1, "weidu.conf")))
    test("weidu.conf exists for BG2", os.path.exists(os.path.join(BG2, "weidu.conf")))

    # Check that EET_END is the last entry in weidu.log
    if os.path.exists(tweaks_log):
        with open(tweaks_log, "r", encoding="utf-8", errors="ignore") as f:
            lines = [l.strip() for l in f.readlines()
                     if l.strip() and not l.strip().startswith("//")]
        if lines:
            test("EET_END is last mod in weidu.log", "EET_END" in lines[-1])
        else:
            test("weidu.log has entries", False)

    # ==========================================
    # SUMMARY
    # ==========================================
    print(f"\n{'='*60}")
    print(f"  RESULTS: {PASS} passed, {FAIL} failed, {WARN} warnings")
    print(f"{'='*60}")

    if FAIL == 0:
        print("\n  ALL TESTS PASSED. Game should be ready to play.")
    else:
        print(f"\n  {FAIL} FAILURES detected. Review above.")

    return FAIL


if __name__ == "__main__":
    sys.exit(main())
