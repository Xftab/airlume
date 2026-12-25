@echo off
rem 24 Dec 2026: run the tests, then save today's research fixes to GitHub.
setlocal
cd /d "%~dp0"
call .venv\Scripts\activate.bat
python -m pytest -q -p no:cacheprovider
if errorlevel 1 (
  echo.
  echo TESTS FAILED. Nothing was saved. Send Claude a screenshot of this window.
  exit /b 1
)
git add -f data\eval\forecast_baselines_2026-12-24.json data\eval\forecast_prereg_development_2026-12-24.json data\eval\paper1_robustness_2026-12-24.json
git add -f "data/eval/paper1_*_2026-12-25.*"
git add -f data\eval\forecast_v3_2026-12-25.json
call save.bat "ResearchFixes"
endlocal
