@echo off
rem Daily quant-radar sweep + new-postings digest. Registered in Task Scheduler
rem at two local times; only the one that lands on 00:05 US Eastern does work,
rem so the run time stays right across US daylight-saving changes.
cd /d "%~dp0"
call .venv\Scripts\activate.bat
set PYTHONUTF8=1
if /i not "%1"=="--now" (
  python -c "from datetime import datetime;from zoneinfo import ZoneInfo;import sys;sys.exit(0 if datetime.now(ZoneInfo('America/New_York')).hour==0 else 1)" || exit /b 0
)
if not exist daily mkdir daily
rem Single instance: a second run would close the shared scan Chrome mid-scan.
2>nul (9>"daily\run.lock" call :main %*) || (echo %date% %time% another run active, skipped>> daily\run.log)
exit /b 0
:main
python -m radar.main --no-email >> daily\run.log 2>&1
python boards_hk.py >> daily\run.log 2>&1
rem LinkedIn 48h scan (read-only; needs the scan Chrome on port 9223 logged in). Failures don't block the digest.
set LS=%LOCALAPPDATA%\linkedin-scan
set JW=%~dp0..\job-search\windows
for /f %%d in ('powershell -NoProfile -Command "Get-Date -f yyyy-MM-dd"') do set TODAY=%%d
start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --user-data-dir="%LOCALAPPDATA%\linkedin-scan-profile" --remote-debugging-port=9223 --window-position=-32000,-32000 --window-size=1280,900 --start-minimized
timeout /t 10 /nobreak >nul
"%LS%\.venv\Scripts\python" -u "%JW%\scan.py" "%LS%\out" > "%LS%\log.txt" 2>&1 && "%LS%\.venv\Scripts\python" -u "%JW%\enrich.py" "%LS%\out\linkedin_%TODAY%.csv" "%LS%\desc" "%JW%\agencies.txt" > "%LS%\enrich_log.txt" 2>&1 && "%LS%\.venv\Scripts\python" "%JW%\report.py" "%LS%\out\linkedin_%TODAY%.csv" "%~dp0..\job-search\simplify_applied.csv" "%LS%\log.txt" "%JW%" "%JW%\agencies.txt" "%LS%\desc" >> daily\run.log 2>&1
"%LS%\.venv\Scripts\python" -u "%JW%\handshake_daily.py" "%~dp0..\job-search\handshake" > "%LS%\handshake_log.txt" 2>&1
"%LS%\.venv\Scripts\python" -c "from playwright.sync_api import sync_playwright as s; p=s().start(); b=p.chromium.connect_over_cdp('http://127.0.0.1:9223'); b.new_browser_cdp_session().send('Browser.close')" >nul 2>&1
python daily_digest.py >> daily\run.log 2>&1
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0drop\push_daily.ps1" >> daily\run.log 2>&1
exit /b 0
