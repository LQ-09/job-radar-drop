# Windows side of the job-search pipeline

This folder mirrors everything that runs on Ling's Windows PC (Ling-Desktop). `drop/push_daily.ps1` re-copies the code here on every daily run, so it stays in sync. The cloud side (aggregation, Simplify dedupe, daily report, email) is described in `../WORKFLOW.md`.

Nothing secret is stored here: no passwords, cookies, tokens or browser profiles.

## Layout

| Path here | Path on the PC |
|---|---|
| `quant-radar/` | `C:\Users\Administrator\claude-transition\quant-radar` |
| `quant-radar/radar/` | firm careers-page sweeper (`python -m radar.main`) |
| `quant-radar/data/*.json` | sweeper state. `jobs.json` is the seen-set used to decide what is "new". |
| `quant-radar/drop/push_daily.ps1` | pushes outputs and this mirror to this repo |
| `job-search/windows/` | `C:\Users\Administrator\claude-transition\job-search\windows` (LinkedIn and Handshake scanners) |
| `job-search/simplify_applied.csv` | Simplify "applied" export, used to skip jobs already applied to |
| `tasks/quant-radar-daily.xml` | Task Scheduler export (import with `schtasks /create /xml ... /tn quant-radar-daily`) |

## Daily schedule

The task `quant-radar-daily` fires at two local times (UTC+8: 12:05 and 13:05). `run_daily.bat` only proceeds when it is 00:xx US Eastern, so it stays right across daylight saving. The task runs through `wscript run_hidden.vbs`, so no console window appears, and it has a 3h limit. A lock file (`daily\run.lock`) prevents two runs from overlapping, which matters because both scanners share one Chrome.

`run_daily.bat` runs these steps in order:

1. `python -m radar.main --no-email` sweeps about 640 firm boards (Greenhouse/Lever/Ashby/Workday...) into `data/jobs.json`.
2. `python boards_hk.py` checks JobsDB/JobStreet/eFinancialCareers HK/SG/UK/US.
3. It starts a dedicated Chrome with profile `%LOCALAPPDATA%\linkedin-scan-profile`, CDP port 9223, off-screen and minimized. Ling is logged in to LinkedIn and Handshake (Georgia Tech) in that profile. The scripts never type credentials.
4. LinkedIn 48h: `scan.py` → `enrich.py` (detail pages) → `report.py`. Output goes to `job-search/linkedin/linkedin_<date>.md/csv`. See `README_linkedin_daily.md`.
5. Handshake 48h: `handshake_daily.py <out>` sorts by newest and keeps cards aged New to 2d. Output goes to `job-search/handshake/handshake_<date>.md/csv`. A status of `NOT LOGGED IN` means someone has to log in again in that Chrome profile.
6. Chrome is closed over CDP.
7. `python daily_digest.py` writes `daily/new_<date>.md` with sections US/UK/SG/HK/CN/Boards/LinkedIn 48h/Handshake 48h.
8. `drop/push_daily.ps1` copies the last 7 days of `new_*`/`linkedin_*` files to the repo root, refreshes this mirror, writes `LAST_RUN.txt`, and pushes to `main`.

## Filters (LinkedIn and Handshake)

Keep quant research/trading, trading, commodity trading and quant strats roles. They must be intern, off-cycle 2027 or entry-level full-time, in US/UK/SG/HK/CN. Drop risk roles, PhD-only roles, Summer 2028, roles needing 2+ years or senior titles, recruiter/agency posts (`agencies.txt`), reposted listings, closed postings, and anything already applied to (Simplify).

## Setup from scratch on a new Windows PC

1. Clone this repo into `C:\Users\Administrator\claude-transition\quant-radar\drop\repo`. Copy `windows/quant-radar` to `...\claude-transition\quant-radar` and `windows/job-search` to `...\claude-transition\job-search`.
2. In `quant-radar`, run `py -3.11 -m venv .venv` and `.venv\Scripts\pip install -r requirements.txt`.
3. Run `py -3.11 -m venv %LOCALAPPDATA%\linkedin-scan\.venv`, then `pip install playwright` in that venv. Playwright only attaches over CDP; no bundled browser is needed.
4. Open Chrome once with `--user-data-dir=%LOCALAPPDATA%\linkedin-scan-profile --remote-debugging-port=9223`, then log in to LinkedIn and Handshake by hand.
5. Run `schtasks /create /xml windows\tasks\quant-radar-daily.xml /tn quant-radar-daily`.
6. Git credentials for `LQ-09` must be in Windows Credential Manager so the push works without prompts.

## Rerun by hand

- Whole pipeline, now, hidden: `wscript quant-radar\run_now_hidden.vbs` (it runs `run_daily.bat --now`).
- Single step: run the command from the list above, from the `quant-radar` folder, with the venv active.
- Upload only: `powershell -ExecutionPolicy Bypass -File quant-radar\drop\push_daily.ps1`.

## Known failure modes

- **No files pushed today:** check `daily\run.log` and `Get-ScheduledTaskInfo quant-radar-daily`. Exit code `0xC000013A` meant the visible console window was closed; the task is now hidden.
- **LinkedIn/Handshake `scan not run today`:** Chrome didn't start, or another run closed it. The lock file now prevents the second case.
- **A run that crosses local midnight** writes files under the next date.
