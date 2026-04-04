$ErrorActionPreference = "Continue"
$bg2 = "C:\Program Files (x86)\Steam\steamapps\common\Baldur's Gate II Enhanced Edition"
$cache = "C:\code\bg-mod-orchestrator\cache"
$weidu = "C:\code\bg-mod-orchestrator\tools\weidu.exe"

function Copy-Mod($ModId, $CacheFolder) {
    $src = Join-Path $cache "$ModId\$CacheFolder"
    $dst = Join-Path $bg2 $CacheFolder
    if (Test-Path $src) {
        if (Test-Path $dst) { Remove-Item $dst -Recurse -Force -ErrorAction SilentlyContinue }
        Copy-Item $src $dst -Recurse -Force
    }
    # Copy setup exe from cache if exists
    Get-ChildItem (Join-Path $cache $ModId) -Filter "setup-*.exe" -ErrorAction SilentlyContinue |
        Select-Object -First 1 | ForEach-Object { Copy-Item $_.FullName (Join-Path $bg2 $_.Name) -Force }
}

function Ensure-Setup($Tp2Name) {
    $exe = Join-Path $bg2 "setup-$Tp2Name.exe"
    if (-not (Test-Path $exe)) { Copy-Item $weidu $exe -Force }
}

function Install($ModId, $CacheFolder, $Tp2Name, [int[]]$Comps) {
    Write-Host "  [$ModId]" -NoNewline
    Copy-Mod $ModId $CacheFolder
    Ensure-Setup $Tp2Name
    $result = & (Join-Path $bg2 "setup-$Tp2Name.exe") --language 0 --no-exit-pause --force-install-list @Comps 2>&1
    $success = ($result | Select-String "SUCCESSFULLY INSTALLED").Count
    $fail = ($result | Select-String "NOT INSTALLED DUE TO ERRORS").Count
    if ($success -gt 0 -and $fail -eq 0) { Write-Host " OK ($success)" }
    elseif ($success -gt 0) { Write-Host " PARTIAL ($success ok, $fail failed)" }
    else { Write-Host " FAILED"; $result | Select-String "ERROR" | Select-Object -Last 2 | ForEach-Object { Write-Host "    $_" } }
}

Set-Location $bg2

# Create weidu.conf
Set-Content (Join-Path $bg2 "weidu.conf") "lang_dir = en_US`nlanguage = 2"

Write-Host "========================================"
Write-Host "  FINAL INSTALL - $(Get-Date)"
Write-Host "========================================"

# --- EET CORE ---
Write-Host "`n--- EET Core (15-20 min) ---"
Copy-Mod "eet" "EET"
# Also copy EET_end, EET_gui from same archive
$eetSrc = Join-Path $cache "eet"
$nested = Get-ChildItem $eetSrc -Directory | Select-Object -First 1
if ($nested) {
    $items = @("EET","EET_end","EET_gui")
    foreach ($i in $items) {
        $s = Join-Path $nested.FullName $i
        if (Test-Path $s) { Copy-Item $s (Join-Path $bg2 $i) -Recurse -Force }
    }
    Get-ChildItem $nested.FullName -Filter "*.exe" | ForEach-Object { Copy-Item $_.FullName (Join-Path $bg2 $_.Name) -Force }
}
# Only create setup-EET.exe -- EET will create EET_end and EET_gui itself
Ensure-Setup "EET"
Write-Host "  [eet] Installing..." -NoNewline
$eetResult = "Y" | & (Join-Path $bg2 "setup-EET.exe") --language 0 --no-exit-pause --force-install-list 0 2>&1
if ($eetResult -match "SUCCESSFULLY INSTALLED") { Write-Host " OK" } else { Write-Host " FAILED"; exit 1 }

# --- TIER 4 ---
Write-Host "`n--- Tier 4: Post-EET ---"
Install "ascension" "ascension" "ascension" @(0)
Install "bg2ub" "ub" "ub" @(0)
Install "transitions" "transitions" "transitions" @(0)

# --- TIER 5: Quest Mods ---
Write-Host "`n--- Tier 5: Quest Mods ---"
Install "dsotsc" "DSotSC" "dsotsc" @(0)
Install "ntotsc" "NTotSC" "ntotsc" @(0)
Install "stone_of_askavar" "SOA" "soa" @(0)
Install "baldurans_seatower" "BST" "bst" @(0)
Install "dark_horizons" "DarkHorizons" "darkhorizons" @(0)
Install "tower_of_deception" "tod" "tod" @(0)
Install "fishing_for_trouble" "FishingForTrouble" "fishingfortrouble" @(0)
Install "sellswords" "Sellswords" "sellswords" @(0)

# --- TIER 5: NPC Mods ---
Write-Host "`n--- Tier 5: NPC Mods ---"
Install "gavin_bg1" "gavin" "gavin" @(0)
Install "gavin_bg2" "gavin_bg2" "gavin_bg2" @(0)
Install "kivan_deheriana" "kivan" "kivan" @(0)
Install "tyris_flare" "tyrisflare" "tyrisflare" @(0)
Install "auren_aseph" "aurenaseph" "aurenaseph" @(0)
Install "coran_bg2" "Coran" "coran" @(0)
Install "hubelpot" "hubelpot" "hubelpot" @(0)
Install "isra_bg2" "isra_bg2" "isra_bg2" @(0)
Install "coran_bg1_friend" "CoranBGFriend" "coranbgfriend" @(0)

# --- TIER 6 ---
Write-Host "`n--- Tier 6: Spell Revisions ---"
Install "spell_revisions" "spell_rev" "spell_rev" @(0,10,20,30)

# --- TIER 7 ---
Write-Host "`n--- Tier 7: Tweaks Anthology ---"
Install "tweaks_anthology" "cdtweaks" "cdtweaks" @(1060,2040,2060,2090,2100,2120,2320,2340,2350,3000,3001,3030,3040,3120,3160,3190,3200)

# --- TIER 8: SCS ---
Write-Host "`n--- Tier 8: SCS (20-30 min) ---"
Install "scs" "stratagems" "stratagems" @(5900,6000,6010,6030,6040,6100,6510,6520,6540,6550,6580,5000)

# --- CUSTOM: Mystic Theurge (after SCS, no cascade) ---
Write-Host "`n--- Custom: Mystic Theurge ---"
$theurge = "C:\code\bg-mod-orchestrator\custom-mods\mystic-theurge"
New-Item -ItemType Directory (Join-Path $bg2 "theurge") -Force -ErrorAction SilentlyContinue | Out-Null
Copy-Item "$theurge\*" (Join-Path $bg2 "theurge\") -Recurse -Force
Copy-Item "$theurge\setup-theurge.tp2" (Join-Path $bg2 "setup-theurge.tp2") -Force
Ensure-Setup "theurge"
Install "mystic_theurge_inline" "theurge" "theurge" @(0)

# --- EET GUI ---
Write-Host "`n--- EET GUI ---"
Write-Host "  [eet_gui]" -NoNewline
$guiResult = & (Join-Path $bg2 "setup-EET_gui.exe") --language 0 --no-exit-pause --force-install-list 0 2>&1
if ($guiResult -match "SUCCESSFULLY") { Write-Host " OK" } else { Write-Host " FAILED" }

# --- EET END (ALWAYS LAST) ---
Write-Host "`n--- EET End (ALWAYS LAST) ---"
Write-Host "  [eet_end]" -NoNewline
$endResult = & (Join-Path $bg2 "setup-EET_end.exe") --language 0 --no-exit-pause --force-install-list 0 2>&1
if ($endResult -match "SUCCESSFULLY") { Write-Host " OK" } else { Write-Host " FAILED" }

Write-Host "`n========================================"
Write-Host "  COMPLETE - $(Get-Date)"
Write-Host "========================================"
