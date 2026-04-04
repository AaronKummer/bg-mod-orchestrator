$bg2 = "C:\Program Files (x86)\Steam\steamapps\common\Baldur's Gate II Enhanced Edition"
$cache = "C:\code\bg-mod-orchestrator\cache\eet"

Write-Host "=== Extracting EET to BG2EE ==="

# Find the nested GitHub source folder
$nested = Get-ChildItem $cache -Directory | Where-Object { $_.Name -like "Gibberlings3*" } | Select-Object -First 1
if (-not $nested) {
    $nested = Get-ChildItem $cache -Directory | Select-Object -First 1
}

if ($nested) {
    Write-Host "Source: $($nested.FullName)"
    # Copy EET, EET_end, EET_gui folders and setup exes
    foreach ($item in (Get-ChildItem $nested.FullName)) {
        $dst = Join-Path $bg2 $item.Name
        if ($item.PSIsContainer) {
            if (Test-Path $dst) { Remove-Item $dst -Recurse -Force }
            Copy-Item $item.FullName $dst -Recurse -Force
            Write-Host "  Copied folder: $($item.Name)"
        } else {
            Copy-Item $item.FullName $dst -Force
            Write-Host "  Copied file: $($item.Name)"
        }
    }
} else {
    Write-Host "ERROR: No EET source folder found in cache"
    exit 1
}

# CRITICAL: Remove setup-EET_end.exe and setup-EET_gui.exe
# EET MUST create these itself from its bundled weidu
Remove-Item (Join-Path $bg2 "setup-EET_end.exe") -Force -ErrorAction SilentlyContinue
Remove-Item (Join-Path $bg2 "setup-EET_gui.exe") -Force -ErrorAction SilentlyContinue
Write-Host "Removed pre-existing setup-EET_end.exe and setup-EET_gui.exe"

# Use EET's bundled weidu or the one from the archive
$setupEET = Join-Path $bg2 "setup-EET.exe"
if (-not (Test-Path $setupEET)) {
    $bundled = Join-Path $bg2 "EET\bin\win32\weidu.exe"
    if (Test-Path $bundled) {
        Copy-Item $bundled $setupEET -Force
        Write-Host "Using EET bundled weidu"
    } else {
        Copy-Item "C:\code\bg-mod-orchestrator\tools\weidu.exe" $setupEET -Force
        Write-Host "Using our weidu"
    }
}

# Verify key files
Write-Host "`nVerifying..."
$checks = @("EET\EET.tp2", "EET_end\EET_end.tp2", "EET_gui\EET_gui.tp2", "setup-EET.exe")
foreach ($c in $checks) {
    $p = Join-Path $bg2 $c
    if (Test-Path $p) { Write-Host "  OK: $c" } else { Write-Host "  MISSING: $c" }
}

# Run EET
Write-Host "`n=== Installing EET Core (15-20 min) ==="
Set-Location $bg2
"Y" | & ".\setup-EET.exe" --language 0 --no-exit-pause --force-install-list 0 2>&1 | ForEach-Object {
    $line = $_
    if ($line -match "SUCCESSFULLY INSTALLED|NOT INSTALLED|ERROR Installing|Detected BG|Is this correct|TLK merging|Installing (BMP|BCS|BAM|CRE|DLG)|mods detected") {
        Write-Host $line
    }
}

# Check result
$log = Get-Content (Join-Path $bg2 "weidu.log") -ErrorAction SilentlyContinue
if ($log -match "EET.TP2") {
    Write-Host "`nEET SUCCESSFULLY INSTALLED"
} else {
    Write-Host "`nEET FAILED - check SETUP-EET.DEBUG"
}
