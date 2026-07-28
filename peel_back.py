#!/usr/bin/env python3
"""Surgically uninstall everything from Spell Revisions onward, in strict reverse
install order, so Ascension (incl. #0) can be reinserted before Spell Revisions.
Driven component-by-component via WeiDU --force-uninstall-list (non-interactive).
"""
import re, subprocess, sys, os

GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Baldur's Gate II Enhanced Edition"
WEIDU = r"C:\code\bg-mod-orchestrator\tools\weidu.exe"
LOG = os.path.join(GAME, "WeiDU.log")

# Mods to peel back (position >=19, Spell Revisions onward). Everything before
# (quests + homemade NPCs) stays untouched.
TARGET_TP2 = [
    "SPELL_REV\\SETUP-SPELL_REV.TP2",
    "FAITHS_AND_POWERS\\FAITHS_AND_POWERS.TP2",
    "SETUP-AAITEMS.TP2",
    "CDTWEAKS\\SETUP-CDTWEAKS.TP2",
    "SETUP-PERMADEATH.TP2",
    "STRATAGEMS\\SETUP-STRATAGEMS.TP2",
    "EET_TWEAKS\\EET_TWEAKS.TP2",
    "EET_END\\EET_END.TP2",
]

def parse_log():
    """Return ordered list of (tp2, component) as installed."""
    out = []
    for line in open(LOG, encoding="utf-8", errors="replace"):
        m = re.match(r"~([^~]+)~ #(\d+) #(\d+)", line)
        if m:
            out.append((m.group(1).upper(), int(m.group(3))))
    return out

def comps_for(tp2, entries):
    t = tp2.upper()
    return [c for (mod, c) in entries if mod == t]

def uninstall(tp2, comps):
    args = [WEIDU, tp2, "--language", "0", "--no-exit-pause",
            "--force-uninstall-list"] + [str(c) for c in comps]
    print(f"\n>>> UNINSTALL {tp2}  comps={comps}", flush=True)
    r = subprocess.run(args, cwd=GAME, input="\n" * 50,
                       capture_output=True, text=True, timeout=3600)
    tail = "\n".join(r.stdout.splitlines()[-6:])
    print(f"    exit={r.returncode}\n    {tail}", flush=True)
    return r.returncode

def main():
    entries = parse_log()
    print(f"start: {len(entries)} components installed", flush=True)
    # reverse install order: last-installed mod first
    for tp2 in reversed(TARGET_TP2):
        entries = parse_log()
        comps = comps_for(tp2, entries)
        if not comps:
            print(f"--- {tp2}: nothing installed, skip", flush=True)
            continue
        rc = uninstall(tp2, comps)
        if rc not in (0, 3):
            print(f"!!! {tp2} uninstall returned {rc} — STOPPING", flush=True)
            sys.exit(1)
        left = comps_for(tp2, parse_log())
        if left:
            print(f"!!! {tp2} still has components {left} — STOPPING", flush=True)
            sys.exit(1)
        print(f"    OK {tp2} fully removed", flush=True)
    print(f"\nDONE. remaining components: {len(parse_log())}", flush=True)

if __name__ == "__main__":
    main()
