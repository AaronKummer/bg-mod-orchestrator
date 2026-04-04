$bg2 = "C:\Program Files (x86)\Steam\steamapps\common\Baldur's Gate II Enhanced Edition"
$weidu = "C:\code\bg-mod-orchestrator\tools\weidu.exe"
Set-Location $bg2

Write-Host "=== Mystic Theurge ==="
$t = "C:\code\bg-mod-orchestrator\custom-mods\mystic-theurge"
New-Item -ItemType Directory (Join-Path $bg2 "theurge") -Force -EA SilentlyContinue | Out-Null
Copy-Item "$t\*" (Join-Path $bg2 "theurge\") -Recurse -Force
Copy-Item "$t\setup-theurge.tp2" (Join-Path $bg2 "setup-theurge.tp2") -Force
Copy-Item $weidu (Join-Path $bg2 "setup-theurge.exe") -Force
$r = & ".\setup-theurge.exe" --language 0 --no-exit-pause --force-install-list 0 2>&1
if ($r -match "SUCCESSFULLY") { Write-Host "  OK" } else { Write-Host "  FAIL" }

Write-Host "=== EET GUI ==="
$r = & ".\setup-EET_gui.exe" --language 0 --no-exit-pause --force-install-list 0 2>&1
if ($r -match "SUCCESSFULLY") { Write-Host "  OK" } else { Write-Host "  FAIL" }

Write-Host "=== EET End ==="
$r = & ".\setup-EET_end.exe" --language 0 --no-exit-pause --force-install-list 0 2>&1
if ($r -match "SUCCESSFULLY") { Write-Host "  OK" } else { Write-Host "  FAIL" }

Write-Host "=== Done ==="
