$bg2 = "C:\Program Files (x86)\Steam\steamapps\common\Baldur's Gate II Enhanced Edition"
$keep = @('Baldur.exe','chitin.key','engine.lua','oalinst.exe','steam_api64.dll','steam_appid.txt','data','dlc','lang','movies','music','scripts','Manuals')

Remove-Item (Join-Path $bg2 'override') -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory (Join-Path $bg2 'override') -Force | Out-Null
Remove-Item (Join-Path $bg2 'weidu_external') -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item (Join-Path $bg2 'weidu.log') -Force -ErrorAction SilentlyContinue

Get-ChildItem $bg2 -Directory | Where-Object { $_.Name -notin $keep } | ForEach-Object {
    Remove-Item $_.FullName -Recurse -Force -ErrorAction SilentlyContinue
}
Get-ChildItem $bg2 -File | Where-Object { $_.Name -notin $keep } | ForEach-Object {
    Remove-Item $_.FullName -Force -ErrorAction SilentlyContinue
}

Set-Content (Join-Path $bg2 'weidu.conf') "lang_dir = en_US`nlanguage = 2"
Write-Host "BG2EE cleaned and weidu.conf created"
