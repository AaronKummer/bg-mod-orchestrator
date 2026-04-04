$ErrorActionPreference = "Continue"
$bg2 = "C:\Program Files (x86)\Steam\steamapps\common\Baldur's Gate II Enhanced Edition"

Set-Location $bg2

Write-Host "============================================"
Write-Host "  EET CLEAN INSTALL - $(Get-Date)"
Write-Host "============================================"

# EET Core
Write-Host "`n=== EET CORE (10-20 min) ==="
$proc = Start-Process -FilePath "$bg2\setup-EET.exe" -ArgumentList "--language 0 --no-exit-pause --force-install-list 0" -RedirectStandardInput "NUL" -PassThru -Wait -NoNewWindow 2>$null
# EET needs Y for path confirmation - try with echo pipe
"Y" | & "$bg2\setup-EET.exe" --language 0 --no-exit-pause --force-install-list 0 2>&1 | Tee-Object -Variable eetOutput
if ($eetOutput -match "SUCCESSFULLY INSTALLED") { Write-Host "  EET: SUCCESS" } else { Write-Host "  EET: CHECK OUTPUT" }

# Tier 4: Early post-EET
$tier4 = @(
    @{id="ascension"; tp2="ascension"; comps=@(0)},
    @{id="bg2ub"; tp2="ub"; comps=@(0)},
    @{id="wheels_of_prophecy"; tp2="wheels"; comps=@(0)},
    @{id="transitions"; tp2="transitions"; comps=@(0)}
)

Write-Host "`n=== TIER 4: Early Post-EET ==="
foreach ($mod in $tier4) {
    Write-Host "  Installing $($mod.id)..."
    # Extract mod
    python -c "import sys; sys.path.insert(0,'.'); from clean_install import extract_to_game; extract_to_game('$($mod.id)', r'$bg2')" 2>$null
    # Copy weidu as setup exe
    $setupName = "setup-$($mod.tp2).exe"
    if (-not (Test-Path "$bg2\$setupName")) {
        Copy-Item "C:\code\bg-mod-orchestrator\tools\weidu.exe" "$bg2\$setupName" -Force
    }
    $compList = $mod.comps -join " "
    & "$bg2\$setupName" --language 0 --no-exit-pause --force-install-list $mod.comps 2>&1 | Select-String "SUCCESSFULLY|ERROR|NOT INSTALLED"
}

# Tier 5: Quest and NPC mods
$tier5 = @(
    @{id="dsotsc"; tp2=$null; comps=@(0)},
    @{id="ntotsc"; tp2=$null; comps=@(0)},
    @{id="stone_of_askavar"; tp2=$null; comps=@(0)},
    @{id="baldurans_seatower"; tp2=$null; comps=@(0)},
    @{id="dark_horizons"; tp2=$null; comps=@(0)},
    @{id="longer_road"; tp2=$null; comps=@(0)},
    @{id="tower_of_deception"; tp2=$null; comps=@(0)},
    @{id="fishing_for_trouble"; tp2=$null; comps=@(0)},
    @{id="sellswords"; tp2=$null; comps=@(0)},
    @{id="gavin_bg1"; tp2=$null; comps=@(0)},
    @{id="gavin_bg2"; tp2=$null; comps=@(0)},
    @{id="kivan_deheriana"; tp2=$null; comps=@(0)},
    @{id="xan_bg2"; tp2="xan"; comps=@(0,48)},
    @{id="fade"; tp2=$null; comps=@(0)},
    @{id="kelsey"; tp2=$null; comps=@(0)},
    @{id="tyris_flare"; tp2=$null; comps=@(0)},
    @{id="auren_aseph"; tp2=$null; comps=@(0)},
    @{id="coran_bg2"; tp2=$null; comps=@(0)},
    @{id="ajantis_bg2"; tp2=$null; comps=@(0)},
    @{id="hubelpot"; tp2=$null; comps=@(0)},
    @{id="isra_bg1"; tp2=$null; comps=@(0)},
    @{id="isra_bg2"; tp2=$null; comps=@(0)},
    @{id="coran_bg1_friend"; tp2=$null; comps=@(0)},
    @{id="crossmod_banter"; tp2=$null; comps=@(0)}
)

Write-Host "`n=== TIER 5: Quest and NPC Mods ==="
foreach ($mod in $tier5) {
    Write-Host "  Installing $($mod.id)..."
    python -c "import sys; sys.path.insert(0,'.'); from clean_install import extract_to_game; extract_to_game('$($mod.id)', r'$bg2')" 2>$null

    # Find tp2
    $tp2Name = $mod.tp2
    if (-not $tp2Name) {
        $tp2File = Get-ChildItem "$bg2" -Filter "setup-*.tp2" -Recurse -ErrorAction SilentlyContinue |
            Where-Object { $_.DirectoryName -like "*$($mod.id)*" -or $_.Name -like "*$($mod.id)*" } |
            Select-Object -First 1
        if (-not $tp2File) {
            $tp2File = Get-ChildItem "C:\code\bg-mod-orchestrator\cache\$($mod.id)" -Filter "*.tp2" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
        }
        if ($tp2File) {
            $tp2Name = $tp2File.BaseName -replace "^setup-", ""
        }
    }

    if ($tp2Name) {
        $setupName = "setup-$tp2Name.exe"
        if (-not (Test-Path "$bg2\$setupName")) {
            Copy-Item "C:\code\bg-mod-orchestrator\tools\weidu.exe" "$bg2\$setupName" -Force
        }
        & "$bg2\$setupName" --language 0 --no-exit-pause --force-install-list $mod.comps 2>&1 | Select-String "SUCCESSFULLY|ERROR|NOT INSTALLED"
    } else {
        Write-Host "    SKIPPED - no tp2 found"
    }
}

# Tier 6: Spell Revisions
Write-Host "`n=== TIER 6: Spell Revisions ==="
python -c "import sys; sys.path.insert(0,'.'); from clean_install import extract_to_game; extract_to_game('spell_revisions', r'$bg2')" 2>$null
Copy-Item "C:\code\bg-mod-orchestrator\tools\weidu.exe" "$bg2\setup-spell_rev.exe" -Force -ErrorAction SilentlyContinue
& "$bg2\setup-spell_rev.exe" --language 0 --no-exit-pause --force-install-list 0 10 20 30 2>&1 | Select-String "SUCCESSFULLY|ERROR|NOT INSTALLED"

# Tier 7: Tweaks Anthology
Write-Host "`n=== TIER 7: Tweaks Anthology ==="
python -c "import sys; sys.path.insert(0,'.'); from clean_install import extract_to_game; extract_to_game('tweaks_anthology', r'$bg2')" 2>$null
Copy-Item "C:\code\bg-mod-orchestrator\tools\weidu.exe" "$bg2\setup-cdtweaks.exe" -Force -ErrorAction SilentlyContinue
& "$bg2\setup-cdtweaks.exe" --language 0 --no-exit-pause --force-install-list 1060 2040 2060 2090 2100 2120 2320 2340 2350 3000 3001 3030 3040 3120 3160 3190 3200 2>&1 | Select-String "SUCCESSFULLY|ERROR|NOT INSTALLED"

# Tier 8: SCS
Write-Host "`n=== TIER 8: SCS (20-30 min) ==="
python -c "import sys; sys.path.insert(0,'.'); from clean_install import extract_to_game; extract_to_game('scs', r'$bg2')" 2>$null
Copy-Item "C:\code\bg-mod-orchestrator\tools\weidu.exe" "$bg2\setup-stratagems.exe" -Force -ErrorAction SilentlyContinue
& "$bg2\setup-stratagems.exe" --language 0 --no-exit-pause --force-install-list 5900 6000 6010 6030 6040 6100 6510 6520 6540 6550 6580 5000 2>&1 | Select-String "SUCCESSFULLY|ERROR|NOT INSTALLED"

# Custom: Mystic Theurge
Write-Host "`n=== CUSTOM: Mystic Theurge ==="
$theurge = "C:\code\bg-mod-orchestrator\custom-mods\mystic-theurge"
New-Item -ItemType Directory "$bg2\theurge" -Force | Out-Null
Copy-Item "$theurge\*" "$bg2\theurge\" -Recurse -Force
Copy-Item "$theurge\setup-theurge.tp2" "$bg2\setup-theurge.tp2" -Force
Copy-Item "C:\code\bg-mod-orchestrator\tools\weidu.exe" "$bg2\setup-theurge.exe" -Force
& "$bg2\setup-theurge.exe" --language 0 --no-exit-pause --force-install-list 0 2>&1 | Select-String "SUCCESSFULLY|ERROR|NOT INSTALLED"

# EET GUI
Write-Host "`n=== EET GUI ==="
& "$bg2\setup-EET_gui.exe" --language 0 --no-exit-pause --force-install-list 0 2>&1 | Select-String "SUCCESSFULLY|ERROR|NOT INSTALLED"

# EET End (ALWAYS LAST)
Write-Host "`n=== EET END (ALWAYS LAST) ==="
& "$bg2\setup-EET_end.exe" --language 0 --no-exit-pause --force-install-list 0 2>&1 | Select-String "SUCCESSFULLY|ERROR|NOT INSTALLED"

Write-Host "`n============================================"
Write-Host "  INSTALL COMPLETE - $(Get-Date)"
Write-Host "============================================"

# Final weidu.log
Write-Host "`nInstalled mods:"
Get-Content "$bg2\weidu.log" | Where-Object { $_ -notmatch "^//" -and $_.Trim() -ne "" }
