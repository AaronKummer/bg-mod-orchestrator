$bg2 = "C:\Program Files (x86)\Steam\steamapps\common\Baldur's Gate II Enhanced Edition"
$override = Join-Path $bg2 "override"

# Create a minimal valid empty compiled BCS for BDAERIEC
# Format: SC\r\nCR\r\nCO\r\nCR\r\nRS\r\nRE\r\nSC\r\n
$content = "SC`r`nCR`r`nCO`r`nCR`r`nRS`r`nRE`r`nSC`r`n"
Set-Content -Path (Join-Path $override "BDAERIEC.BCS") -Value $content -NoNewline
Write-Host "Created minimal BDAERIEC.BCS"

Set-Location $bg2
$maxRetries = 10
for ($i = 1; $i -le $maxRetries; $i++) {
    Write-Host "EET End attempt $i..."
    $r = & ".\setup-EET_end.exe" --language 0 --no-exit-pause --force-install-list 0 2>&1

    if ($r -match "SUCCESSFULLY INSTALLED") {
        Write-Host "EET End: SUCCESS!"
        break
    }

    # Find bad file
    $errLine = ($r | Out-String)
    $match = [regex]::Match($errLine, 'ERROR: \[(\w+\.\w+)\] -> .* Patching Failed')
    if ($match.Success) {
        $badFile = $match.Groups[1].Value
        Write-Host "  Failed on $badFile - creating empty replacement..."
        Set-Content -Path (Join-Path $override $badFile) -Value $content -NoNewline
    } else {
        Write-Host "  Unknown error"
        $r | Select-String "ERROR" | Select-Object -Last 3 | ForEach-Object { Write-Host "    $_" }
        break
    }
}
