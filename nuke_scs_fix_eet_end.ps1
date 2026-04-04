$bg2 = "C:\Program Files (x86)\Steam\steamapps\common\Baldur's Gate II Enhanced Edition"
$override = Join-Path $bg2 "override"

# Remove ALL .BCS files from override that were created/modified after Tweaks Anthology
# (which was the last successful install before SCS)
# SCS creates hundreds of BCS files - remove them all so EET End uses originals from BIF
$scsTime = Get-Date "2026-04-02 21:00:00"  # SCS started around this time
$removed = 0
Get-ChildItem $override -Filter "*.BCS" | Where-Object { $_.LastWriteTime -gt $scsTime } | ForEach-Object {
    Remove-Item $_.FullName -Force -ErrorAction SilentlyContinue
    $removed++
}
Write-Host "Removed $removed BCS files modified after SCS install time"

# Also remove weidu_external/backup/stratagems entirely
$scsBackup = Join-Path $bg2 "weidu_external\backup\stratagems"
if (Test-Path $scsBackup) {
    Remove-Item $scsBackup -Recurse -Force -ErrorAction SilentlyContinue
    Write-Host "Removed SCS backup folder"
}

# Also remove weidu_external/workspace (SCS temp files)
$workspace = Join-Path $bg2 "weidu_external\workspace"
if (Test-Path $workspace) {
    Remove-Item $workspace -Recurse -Force -ErrorAction SilentlyContinue
    Write-Host "Removed SCS workspace"
}

# Now try EET End with retry loop for any remaining bad files
Set-Location $bg2
$maxRetries = 5
for ($i = 1; $i -le $maxRetries; $i++) {
    Write-Host "`nEET End attempt $i..."
    $r = & ".\setup-EET_end.exe" --language 0 --no-exit-pause --force-install-list 0 2>&1

    if ($r -match "SUCCESSFULLY INSTALLED") {
        Write-Host "EET End: SUCCESS!"
        break
    }

    $errorMatch = $r | Select-String "ERROR: \[(\w+\.BCS)\]" | Select-Object -First 1
    if ($errorMatch) {
        $badFile = [regex]::Match($errorMatch.Line, '\[(\w+\.BCS)\]').Groups[1].Value
        Write-Host "  Failed on $badFile - removing and retrying..."
        Remove-Item (Join-Path $override $badFile) -Force -ErrorAction SilentlyContinue
    } else {
        Write-Host "  Failed with unknown error"
        $r | Select-String "ERROR" | Select-Object -Last 3 | ForEach-Object { Write-Host "    $_" }
        break
    }
}
