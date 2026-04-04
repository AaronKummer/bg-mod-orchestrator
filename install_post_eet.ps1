$bg2 = "C:\Program Files (x86)\Steam\steamapps\common\Baldur's Gate II Enhanced Edition"
$cache = "C:\code\bg-mod-orchestrator\cache"
$weidu = "C:\code\bg-mod-orchestrator\tools\weidu.exe"

function I($id, $folder, $tp2, [int[]]$c) {
    Write-Host "  [$id]" -NoNewline
    $src = Join-Path $cache "$id\$folder"
    $dst = Join-Path $bg2 $folder
    if (Test-Path $src) {
        if (Test-Path $dst) { Remove-Item $dst -Recurse -Force -EA SilentlyContinue }
        Copy-Item $src $dst -Recurse -Force
    }
    $exe = Join-Path $bg2 "setup-$tp2.exe"
    if (-not (Test-Path $exe)) { Copy-Item $weidu $exe -Force }
    $r = & $exe --language 0 --no-exit-pause --force-install-list @c 2>&1
    $ok = ($r | Select-String "SUCCESSFULLY INSTALLED").Count
    $fail = ($r | Select-String "NOT INSTALLED DUE TO ERRORS").Count
    if ($ok -gt 0 -and $fail -eq 0) { Write-Host " OK ($ok)" }
    elseif ($ok -gt 0) { Write-Host " PARTIAL ($ok ok, $fail fail)" }
    else { Write-Host " FAIL" }
}

Set-Location $bg2
Write-Host "=== POST-EET INSTALL $(Get-Date) ==="

Write-Host "`n-- Tier 4 --"
I "ascension" "ascension" "ascension" @(0)
I "bg2ub" "ub" "ub" @(0)
I "transitions" "transitions" "transitions" @(0)

Write-Host "`n-- Tier 5: Quest --"
I "dsotsc" "DSotSC" "dsotsc" @(0)
I "ntotsc" "NTotSC" "ntotsc" @(0)
I "stone_of_askavar" "SOA" "soa" @(0)
I "baldurans_seatower" "BST" "bst" @(0)
I "dark_horizons" "DarkHorizons" "darkhorizons" @(0)
I "tower_of_deception" "tod" "tod" @(0)
I "fishing_for_trouble" "FishingForTrouble" "fishingfortrouble" @(0)
I "sellswords" "Sellswords" "sellswords" @(0)

Write-Host "`n-- Tier 5: NPC --"
I "gavin_bg1" "gavin" "gavin" @(0)
I "gavin_bg2" "gavin_bg2" "gavin_bg2" @(0)
I "kivan_deheriana" "kivan" "kivan" @(0)
I "tyris_flare" "tyrisflare" "tyrisflare" @(0)
I "auren_aseph" "aurenaseph" "aurenaseph" @(0)
I "coran_bg2" "Coran" "coran" @(0)
I "hubelpot" "hubelpot" "hubelpot" @(0)
I "isra_bg2" "isra_bg2" "isra_bg2" @(0)
I "coran_bg1_friend" "CoranBGFriend" "coranbgfriend" @(0)

Write-Host "`n-- Tier 6: Spells --"
I "spell_revisions" "spell_rev" "spell_rev" @(0,10,20,30)

Write-Host "`n-- Tier 7: Tweaks --"
I "tweaks_anthology" "cdtweaks" "cdtweaks" @(1060,2040,2060,2090,2100,2120,2320,2340,2350,3000,3001,3030,3040,3120,3160,3190,3200)

Write-Host "`n-- Tier 8: SCS (20-30 min) --"
I "scs" "stratagems" "stratagems" @(5900,6000,6010,6030,6040,6100,6510,6520,6540,6550,6580,5000)

Write-Host "`n-- Mystic Theurge --"
$t = "C:\code\bg-mod-orchestrator\custom-mods\mystic-theurge"
New-Item -ItemType Directory (Join-Path $bg2 "theurge") -Force -EA SilentlyContinue | Out-Null
Copy-Item "$t\*" (Join-Path $bg2 "theurge\") -Recurse -Force
Copy-Item "$t\setup-theurge.tp2" (Join-Path $bg2 "setup-theurge.tp2") -Force
Copy-Item $weidu (Join-Path $bg2 "setup-theurge.exe") -Force
& (Join-Path $bg2 "setup-theurge.exe") --language 0 --no-exit-pause --force-install-list 0 2>&1 |
    Select-String "SUCCESSFULLY|NOT INSTALLED" | ForEach-Object { Write-Host "  $_" }

Write-Host "`n-- EET GUI --"
& (Join-Path $bg2 "setup-EET_gui.exe") --language 0 --no-exit-pause --force-install-list 0 2>&1 |
    Select-String "SUCCESSFULLY|NOT INSTALLED" | ForEach-Object { Write-Host "  $_" }

Write-Host "`n-- EET End (LAST) --"
& (Join-Path $bg2 "setup-EET_end.exe") --language 0 --no-exit-pause --force-install-list 0 2>&1 |
    Select-String "SUCCESSFULLY|NOT INSTALLED" | ForEach-Object { Write-Host "  $_" }

Write-Host "`n=== DONE $(Get-Date) ==="
