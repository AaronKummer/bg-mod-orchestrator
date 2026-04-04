$bg2 = "C:\Program Files (x86)\Steam\steamapps\common\Baldur's Gate II Enhanced Edition"
$override = Join-Path $bg2 "override"

# Remove all SCS-created files that might have parse errors
Get-ChildItem $override -Filter "DW#*" -ErrorAction SilentlyContinue | Remove-Item -Force
Remove-Item (Join-Path $override "BDABISHA.BCS") -Force -ErrorAction SilentlyContinue
Remove-Item (Join-Path $override "BALTHFT2.BCS") -Force -ErrorAction SilentlyContinue
Write-Host "Cleaned SCS artifacts"

Set-Location $bg2
$r = & ".\setup-EET_end.exe" --language 0 --no-exit-pause --force-install-list 0 2>&1
$success = $r | Select-String "SUCCESSFULLY INSTALLED"
$error_line = $r | Select-String "Patching Failed"

if ($success) {
    Write-Host "EET End: OK"
} elseif ($error_line) {
    Write-Host "EET End: FAIL"
    Write-Host $error_line
    # Try to extract the failing filename and remove it
    $match = [regex]::Match($error_line, '\[(\w+\.BCS)\]')
    if ($match.Success) {
        $badFile = $match.Groups[1].Value
        Write-Host "Removing $badFile and retrying..."
        Remove-Item (Join-Path $override $badFile) -Force -ErrorAction SilentlyContinue
        $r2 = & ".\setup-EET_end.exe" --language 0 --no-exit-pause --force-install-list 0 2>&1
        if ($r2 -match "SUCCESSFULLY INSTALLED") { Write-Host "EET End: OK (retry)" }
        else {
            $err2 = $r2 | Select-String "Patching Failed"
            Write-Host "EET End: STILL FAILING - $err2"
        }
    }
} else {
    Write-Host "EET End: FAIL (unknown reason)"
}
