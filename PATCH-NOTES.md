# EET Mod Suite - Patch Notes

## 2026-07-24 — Orchestrator fixes (full 128-component install achieved)

Reworked the installer to actually complete an end-to-end EET mega install. Root-cause fixes to `orchestrator.py`:

- **Accept WeiDU exit code 3** ("installed with warnings") as success — was treating it as failure and halting. This was the primary blocker; most mods install with warnings.
- **`--language 0`** added to all WeiDU calls — stops the interactive "Choose your language" prompt from hanging the install.
- **`input="Y\n"*300`** on the subprocess — auto-confirms prompts like EET's BG:EE-path confirmation (was failing with `End_of_file`).
- **Zipball-wrapper flattening** in `extract_mod()` — GitHub downloads extract into `Owner-Repo-hash/` dirs, which broke every mod's self-reference (killed EET core).
- **Resume support** — skips mods already in WeiDU.log so a mid-run failure doesn't re-run EET.
- **Stop-on-failure** — `run_install` now returns instead of `break` (was only breaking the current tier and cascading through broken installs).
- **DLC Merger "both dirs"** now extracts into each game dir (was only extracting to BG2 → BG1 mods failed the "DLC Merger required" check).
- **Timeout 30 min → 3 hr** — SCS with many components exceeds 30 min.

Manifest: corrected 35 wrong tp2 paths + component numbers (Ascension, SCS, spell_rev, etc.), wired in homemade mods, configured Faiths & Powers (nuFnP). Original saved as `mod_manifest.backup.json`.

Data fix: `override/stats.ids` was corrupted (entries split into duplicate lines), which broke script recompilation and blocked EET End; restored from the pre-SCS WeiDU backup.

Result: clean 128-component EET trilogy (BG1→SoD→BG2→ToB), all custom mods included.

## 2026-04-06

### Rengoku v1.1 - NPC Banters
Added 9 banter dialogues with 6 NPCs. Rengoku is no longer silent in the party.

**Base game NPC banters:**
- **Minsc x2** - Boo interrogation ("Is he perhaps a very small, very furry demon?"), then bonding over protecting the weak as oath-brothers
- **Imoen x2** - Cheese theft and food sharing, then a raw conversation about smiling as armor and the cost of being the positive one
- **Jaheira x1** - She tells him to be quiet. He cannot. She offers druidic meditation training. He accepts at maximum volume.
- **Edwin x1** - Edwin demands to know how fire works without the Weave. Rengoku explains breathing. Edwin is horrified, fascinated, and already planning experiments. "(Simeon, eat your heart out.)"
- **Viconia x1** - He sees through her. She threatens him. He leaves bread and cheese on a rock and walks away.

**Cross-mod banters (requires Elric mod):**
- **Elric x2** - The optimist vs. the nihilist. "Hope is easy. Courage is doing the right thing when you have no hope at all." Then: fire that protects vs. fire that consumes, and why they fight side by side.

Elric banters are conditionally compiled -- Rengoku installs cleanly without Elric.

Banters fire out of combat with 30-minute cooldown between them.

---

### Violet v1.1 - Interdimensional Appearances + Item Fixes

**New: Two post-Candlekeep appearances with Null Drift crossover lore.**

Violet now manifests at two additional BG1 locations after the initial Candlekeep encounter, drawing connections between the Iron Throne and MegaCorp from the Null Drift universe.

**Friendly Arm Inn appearance:**
- Violet detects planar thin spot, manifests to warn about dimensional travelers being drawn to Faerun
- References "a city of neon and rain" and "a delivery boy who stumbled into something much larger than himself" (Ghost)
- First MegaCorp / NexaCorp / Iron Throne corporate parallel
- "When powerful people offer gifts, ask what the leash looks like"

**Iron Throne HQ appearance:**
- Most urgent manifestation -- Violet recognizes the Iron Throne's organizational topology as identical to MegaCorp's network
- References Nyx being wired into MegaCorp's neural network as infrastructure
- Player can mention Sarevok -- Violet compares him to Rezz (MegaCorp's weaponized enforcer)
- Player can ask about Nyx -- "a boy with a stolen hacking device was fighting his way up a tower to reach her"
- Closing line: "The Weave and the Network and the Flame and the Balance -- they are all the same thing. Connection."

**Crossover ties established:**
- Iron Throne = MegaCorp/NexaCorp (same corporate pattern across realities)
- CortexLink = dark mirror of the Weave
- Ghost = parallel to Charname (unlikely hero vs. corporate power)
- Rezz = parallel to Sarevok (weapon someone else is aiming)
- Rengoku, Elric, Charname = signals drawn together across dimensions

References to Rengoku/Elric are flavor text only -- Violet works standalone without those mods installed. If they're not present, Violet's mentions become mysterious foreshadowing.

**Item fixes:**
- Tech Ring: icons fixed to base game resources (IRING06/CRING06)
- Moonblade Katana: icons fixed (ISW1H44/GSW1H44/CSW1H44)
- Moonbow: icons fixed (IBOW05/GBOW05/CBOW05)

---

### Custom Items (aaitems) v1.1 - Monofilament Whip Rework

**Monofilament Whip completely rebuilt.**

Previously based on a wand (unequippable in weapon slot) then a dagger (no visual effects on melee). Now based on `eneblade.itm` (Energy Blades).

- **Visual:** Spinning energy disc projectile on every attack
- **Enchantment:** +3 (was +4)
- **Damage:** 1d4+2, THAC0 +3, speed factor 1
- **Special:** 5% vorpal strike (save vs. death at -4)
- **On-hit:** Purple glow pulse on target (3 seconds)
- Not copyable flag removed so it persists in inventory properly

**+5 Cespenar upgrade:** 8% vorpal, THAC0 +5, damage +4, speed 0

---

### Dependency Map
```
Violet -----> standalone (references Rengoku/Elric as flavor only)
Rengoku ----> standalone (Elric banters conditionally compiled)
Elric ------> standalone
aaitems ----> standalone (whip given by Violet's dialogue if Violet installed)
```

All mods safe to install individually or in any combination.
