$ErrorActionPreference = 'Continue'
$repo = Join-Path $PSScriptRoot 'repo'
$root = Split-Path $PSScriptRoot -Parent
$js = Join-Path $root '..\job-search'
$li = Join-Path $js 'linkedin'
if (-not (Test-Path (Join-Path $repo '.git'))) { exit 1 }
git -C $repo pull -q --rebase origin main

$cutoff = (Get-Date).AddDays(-7)
Get-ChildItem (Join-Path $root 'daily\new_*.md'), (Join-Path $li 'linkedin_*.md'), (Join-Path $li 'linkedin_*.csv') -ErrorAction SilentlyContinue |
  Where-Object LastWriteTime -gt $cutoff | Copy-Item -Destination $repo -Force

# Mirror the Windows-side code so another agent can rebuild the flow from the repo alone.
$win = Join-Path $repo 'windows'
$qr = Join-Path $win 'quant-radar'
$jw = Join-Path $win 'job-search\windows'
foreach ($d in $qr, $jw, (Join-Path $qr 'radar'), (Join-Path $qr 'data'), (Join-Path $qr 'drop'), (Join-Path $win 'tasks')) {
  New-Item -ItemType Directory -Force $d | Out-Null
}
Get-ChildItem $root -File | Where-Object { $_.Extension -in '.py', '.bat', '.vbs', '.yaml', '.txt', '.csv', '.md' -or $_.Name -eq '.gitignore' } |
  Copy-Item -Destination $qr -Force
Copy-Item (Join-Path $root 'radar\*.py') (Join-Path $qr 'radar') -Force
Copy-Item (Join-Path $root 'data\*.json') (Join-Path $qr 'data') -Force
Copy-Item (Join-Path $PSScriptRoot 'push_daily.ps1') (Join-Path $qr 'drop') -Force
Get-ChildItem (Join-Path $js 'windows') -File | Where-Object { $_.Extension -in '.py', '.txt' -or $_.Name -like 'README*' } |
  Where-Object { $_.Name -notlike 'linkedin_*' } | Copy-Item -Destination $jw -Force
Copy-Item (Join-Path $js 'simplify_applied.csv') (Join-Path $win 'job-search') -Force -ErrorAction SilentlyContinue
Export-ScheduledTask -TaskName 'quant-radar-daily' | Set-Content -Encoding Unicode (Join-Path $win 'tasks\quant-radar-daily.xml')

$stamp = Get-Date -Format 'yyyy-MM-dd HH:mm'
Set-Content -Encoding utf8 (Join-Path $repo 'LAST_RUN.txt') $stamp
git -C $repo add -A
git -C $repo commit -q -m "daily $stamp"
for ($i = 0; $i -lt 4; $i++) {
  git -C $repo push -q origin HEAD:main
  if ($LASTEXITCODE -eq 0) { exit 0 }
  Start-Sleep -Seconds (5 * [math]::Pow(2, $i))
  git -C $repo pull -q --rebase origin main
}
exit 1
