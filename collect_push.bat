@echo off
rem Airlume: hourly collect + commit + push, from the laptop.
rem
rem WHY THIS EXISTS. From 25 Oct 2026 the Punjab EPA portal stopped answering
rem GitHub Actions runners (likely an IP geo-block on datacenter addresses). The
rem portal is fine from a Pakistan residential IP, so the EPA fetch is done on
rem the laptop again and pushed to GitHub. Open-Meteo CAMS still runs in the
rem cloud. Both machines run every source, so both write the same month files;
rem see step 3 for how that conflict is now handled.
rem
rem Run by Windows Task Scheduler (registered by schedule.bat). Safe to run
rem while editing the project: it only commits data\archive, pulls with
rem --autostash, and only pushes if there is something new.
setlocal
cd /d "%~dp0"
call .venv\Scripts\activate.bat

rem 0. 11 Dec 2026: keep a log. Until now every run's output went nowhere, so a
rem    step that failed every hour was invisible: the calendar step added this
rem    morning was refused by the portal on its first run and nothing said so. The
rem    log lives outside the repository (K:\airlume_work\logs, per the disk rules),
rem    is appended to each run and rolled over at about 5 MB.
rem    PYTHONUTF8 matters: with output redirected to a file, Windows Python writes in
rem    the locale code page, and one non-ASCII character in a message would crash
rem    the collector it came from.
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "LOGDIR=%~dp0..\airlume_work\logs"
if not exist "%LOGDIR%" mkdir "%LOGDIR%"
set "LOG=%LOGDIR%\collect_push.log"
if exist "%LOG%" for %%F in ("%LOG%") do if %%~zF GTR 5000000 move /y "%LOG%" "%LOG%.old" >nul
echo.>>"%LOG%"
echo ==== %date% %time% ====>>"%LOG%"

rem 1. Fetch and write to the CSV archive.
python scripts\collect_hourly.py >>"%LOG%" 2>&1
if errorlevel 1 (
  echo [collect_push] every source failed; nothing to push>>"%LOG%"
  echo [collect_push] every source failed; nothing to push
  exit /b 1
)

rem 1b. 11 Dec 2026: every other station on the portal (63 to 67 of them, 39 cities).
rem     Built and tested on 4 Dec but never scheduled, so no non-Lahore history was
rem     being kept. Readers that mean Lahore now filter with archive.lahore_only, so
rem     these rows cannot leak into the Lahore figures. A failure here never stops the
rem     Lahore collection above or the push below.
python scripts\collect_network.py >>"%LOG%" 2>&1
if errorlevel 1 echo [collect_push] network collection failed this round; Lahore data unaffected>>"%LOG%"

rem 1c. REMOVED the same afternoon (11 Dec 2026). The portal's daily calendar endpoint,
rem     /api/aqi-calendar-data, answers 403 "Request not allowed" to any request that
rem     does not come from inside its own pages; it is behind the portal's bot guard.
rem     This morning's test ran from inside the page and could not show that. Getting
rem     past the guard with browser-like headers would be bypassing an access control
rem     the agency chose to put there, so the step is not scheduled. The code stays
rem     (airlume\collectors\epa_calendar.py, scripts\collect_calendar.py) for the day
rem     the EPA grants access; see docs\research\portal-reconstruction-2026-12-11.md.

rem 2. Stage only data\archive. Any other working-tree changes stay untouched.
git add data\archive
git diff --cached --quiet
if errorlevel 1 (
  git commit -q -m "data hourly collection from laptop" >>"%LOG%" 2>&1
) else (
  echo [collect_push] nothing new to commit>>"%LOG%"
  exit /b 0
)

rem 3. Pull with rebase. --autostash protects any work in progress from being clobbered.
rem    -X theirs keeps the laptop version of a conflicting hunk in any other file.
rem    6 Nov 2026: for the archive CSVs that was the cause of data loss. When the
rem    laptop woke after a night asleep, its CAMS rows and the cloud's CAMS rows were
rem    both appended at the same place, and -X theirs threw the cloud's away
rem    (7,215 rows lost between 24 Oct and 6 Nov, all restored from git history by
rem    scripts\recover_archive_rows.py). .gitattributes now gives data/archive/**/*.csv
rem    the built-in union merge, which keeps both sides' lines; -X theirs no longer
rem    applies to those files.
git pull -q --rebase -X theirs --autostash >>"%LOG%" 2>&1
if errorlevel 1 (
  git rebase --abort 2>nul
  echo [collect_push] pull failed; your work is safe locally. Run save by hand later.>>"%LOG%"
  echo [collect_push] pull failed; your work is safe locally. Run save by hand later.
  exit /b 1
)

rem 4. Push.
git push -q >>"%LOG%" 2>&1
if errorlevel 1 (
  echo [collect_push] push failed; your work is safe locally. Check the internet, then run save by hand.>>"%LOG%"
  echo [collect_push] push failed; your work is safe locally. Check the internet, then run save by hand.
  exit /b 1
)
echo [collect_push] pushed>>"%LOG%"
echo [collect_push] pushed
endlocal
