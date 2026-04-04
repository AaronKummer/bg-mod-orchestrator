$ErrorActionPreference = "Continue"
$bg2 = "C:\Program Files (x86)\Steam\steamapps\common\Baldur's Gate II Enhanced Edition"
$cache = "C:\code\bg-mod-orchestrator\cache"
$weidu = "C:\code\bg-mod-orchestrator\tools\weidu.exe"

function Install-Mod {
    param($ModId, $CacheFolder, $Tp2Name, [int[]]$Components)

    Write-Host "`n  [$ModId] Copying..."
    $src = Join-Path $cache "$ModId\$CacheFolder"
    $dst = Join-Path $bg2 $CacheFolder
    if (Test-Path $src) {
        if (Test-Path $dst) { Remove-Item $dst -Recurse -Force -ErrorAction SilentlyContinue }
        Copy-Item $src $dst -Recurse -Force
    }
    # Also copy any setup exe from cache
    $setupSrc = Get-ChildItem (Join-Path $cache $ModId) -Filter "setup-*.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($setupSrc) {
        Copy-Item $setupSrc.FullName (Join-Path $bg2 $setupSrc.Name) -Force
    }

    $setupExe = "setup-$Tp2Name.exe"
    $setupPath = Join-Path $bg2 $setupExe
    if (-not (Test-Path $setupPath)) {
        Copy-Item $weidu $setupPath -Force
    }

    Write-Host "  [$ModId] Installing $Tp2Name components=[$($Components -join ', ')]..."
    & $setupPath --language 0 --no-exit-pause --force-install-list @Components 2>&1 |
        ForEach-Object {
            if ($_ -match "SUCCESSFULLY INSTALLED|NOT INSTALLED|ERROR Installing") {
                Write-Host "    $_"
            }
        }
}

Write-Host "============================================"
Write-Host "  INSTALLING REMAINING MODS - $(Get-Date)"
Write-Host "============================================"

Set-Location $bg2

# --- NPC Mods (Tier 5) ---
Write-Host "`n### TIER 5: NPC AND QUEST MODS ###"

Install-Mod "longer_road" "LongerRoad" "longerroad" @(0)
Install-Mod "tower_of_deception" "tod" "tod" @(0)
Install-Mod "fishing_for_trouble" "FishingForTrouble" "fishingfortrouble" @(0)
Install-Mod "sellswords" "Sellswords" "sellswords" @(0)
Install-Mod "xan_bg2" "Xan" "xan" @(0, 48)
Install-Mod "kelsey" "kelsey" "kelsey" @(0)
Install-Mod "fade" "fade" "fade" @(0)
Install-Mod "tyris_flare" "tyrisflare" "tyrisflare" @(0)
Install-Mod "auren_aseph" "aurenaseph" "aurenaseph" @(0)
Install-Mod "coran_bg2" "Coran" "coran" @(0)
Install-Mod "ajantis_bg2" "ajantisbg2" "ajantisbg2" @(0)
Install-Mod "hubelpot" "hubelpot" "hubelpot" @(0)
Install-Mod "isra_bg2" "isra_bg2" "isra_bg2" @(0)
Install-Mod "coran_bg1_friend" "CoranBGFriend" "coranbgfriend" @(0)

# --- Spell Revisions (Tier 6) ---
Write-Host "`n### TIER 6: SPELL REVISIONS ###"
Install-Mod "spell_revisions" "spell_rev" "spell_rev" @(0, 10, 20, 30)

# --- Tweaks Anthology (Tier 7) ---
Write-Host "`n### TIER 7: TWEAKS ANTHOLOGY ###"
Install-Mod "tweaks_anthology" "cdtweaks" "cdtweaks" @(1060, 2040, 2060, 2090, 2100, 2120, 2320, 2340, 2350, 3000, 3001, 3030, 3040, 3120, 3160, 3190, 3200)

# --- SCS (Tier 8) ---
Write-Host "`n### TIER 8: SCS (20-30 MIN) ###"
Install-Mod "scs" "stratagems" "stratagems" @(5900, 6000, 6010, 6030, 6040, 6100, 6510, 6520, 6540, 6550, 6580, 5000)

# --- Reinstall Mystic Theurge (will be uninstalled by SCS dependency chain) ---
Write-Host "`n### REINSTALL MYSTIC THEURGE ###"
$theurge = "C:\code\bg-mod-orchestrator\custom-mods\mystic-theurge"
New-Item -ItemType Directory "$bg2\theurge" -Force -ErrorAction SilentlyContinue | Out-Null
Copy-Item "$theurge\*" "$bg2\theurge\" -Recurse -Force
Copy-Item "$theurge\setup-theurge.tp2" "$bg2\setup-theurge.tp2" -Force
Copy-Item $weidu "$bg2\setup-theurge.exe" -Force
& "$bg2\setup-theurge.exe" --language 0 --no-exit-pause --force-install-list 0 2>&1 |
    ForEach-Object { if ($_ -match "SUCCESSFULLY|ERROR|NOT INSTALLED") { Write-Host "    $_" } }

# --- Reinstall EET End (ALWAYS LAST) ---
Write-Host "`n### EET END (ALWAYS LAST) ###"
# Need to uninstall and reinstall since new mods were added after it
& "$bg2\setup-EET_end.exe" --language 0 --no-exit-pause --force-uninstall-list 0 2>&1 | Out-Null
& "$bg2\setup-EET_end.exe" --language 0 --no-exit-pause --force-install-list 0 2>&1 |
    ForEach-Object { if ($_ -match "SUCCESSFULLY|ERROR|NOT INSTALLED") { Write-Host "    $_" } }

Write-Host "`n============================================"
Write-Host "  DONE - $(Get-Date)"
Write-Host "============================================"
Write-Host "`nFinal weidu.log:"
Get-Content "$bg2\weidu.log" | Where-Object { $_ -notmatch "^//" -and $_.Trim() -ne "" } | ForEach-Object { Write-Host "  $_" }
