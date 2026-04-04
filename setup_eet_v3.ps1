$bg2 = "C:\Program Files (x86)\Steam\steamapps\common\Baldur's Gate II Enhanced Edition"
$cache = "C:\code\bg-mod-orchestrator\cache\eet"

Write-Host "=== Copying EET to BG2EE ==="
$nested = Get-ChildItem $cache -Directory | Where-Object { $_.Name -like "Gibberlings3*" } | Select-Object -First 1
foreach ($item in (Get-ChildItem $nested.FullName)) {
    $dst = Join-Path $bg2 $item.Name
    if ($item.PSIsContainer) {
        if (Test-Path $dst) { Remove-Item $dst -Recurse -Force }
        Copy-Item $item.FullName $dst -Recurse -Force
    } else {
        Copy-Item $item.FullName $dst -Force
    }
}
Write-Host "Files copied"

# Pre-create setup-EET_end.exe and setup-EET_gui.exe using EET's bundled weidu
# This way EET's COPY command overwrites a file it owns (same binary)
$bundledWeidu = Join-Path $bg2 "EET\bin\win32\weidu.exe"
if (Test-Path $bundledWeidu) {
    Copy-Item $bundledWeidu (Join-Path $bg2 "setup-EET_end.exe") -Force
    Copy-Item $bundledWeidu (Join-Path $bg2 "setup-EET_gui.exe") -Force
    Write-Host "Pre-created setup-EET_end.exe and setup-EET_gui.exe from EET's bundled weidu"
}

# Verify
Get-ChildItem $bg2 -Filter "setup-*.exe" | ForEach-Object { Write-Host "  $($_.Name) ($($_.Length) bytes)" }

Set-Location $bg2
Write-Host "`n=== Installing EET (15-20 min) ==="
"Y" | & ".\setup-EET.exe" --language 0 --no-exit-pause --force-install-list 0 2>&1 | ForEach-Object {
    if ($_ -match "SUCCESSFULLY|NOT INSTALLED|ERROR Installing|Detected BG|mods detected|TLK|Installing (BAM|BCS|CRE|DLG)") {
        Write-Host $_
    }
}

$log = Get-Content (Join-Path $bg2 "weidu.log") -ErrorAction SilentlyContinue
if ($log -match "EET.TP2") { Write-Host "`nEET INSTALLED OK" } else { Write-Host "`nEET FAILED" }
