@echo off
rem 1 Jan 2027: publish the website with GitHub Pages. Saves only the website files,
rem the New Year date fix and the records. Other unsaved work is left alone.
setlocal
cd /d "%~dp0"
call .venv\Scripts\activate.bat
python -m pytest -p no:cacheprovider tests\test_site_data_2026_12_18.py tests\test_year_rollover_2027_01_01.py tests\test_epa_page_extras.py tests\test_network_collection_2026_12_04.py tests\test_portal_parity_network_2026_12_02.py
if errorlevel 1 (
  echo.
  echo TESTS FAILED. Nothing was published. Send Claude a screenshot of this window.
  exit /b 1
)
git add -- .github/workflows/site.yml requirements-site.txt publish_site.bat docs/site/index.html docs/site/copy.json docs/site/og.png docs/site/site-workflow.yml docs/site/sw.js docs/site/manifest.webmanifest docs/site/icon-192.png docs/site/icon-512.png docs/site/icon-maskable-512.png tests/test_site_data_2026_12_18.py data/registry/stations_network.csv tests/test_network_collection_2026_12_04.py tests/test_portal_parity_network_2026_12_02.py scripts/build_site_data_2026_12_18.py airlume/collectors/epa.py tests/test_epa_page_extras.py tests/test_year_rollover_2027_01_01.py docs/HISTORY.md docs/STATUS.md docs/plan/plan.md docs/pdf/Airlume_Complete_Project_Plan.pdf
if errorlevel 1 goto failed
git rm -r -q --ignore-unmatch pages-test .github/workflows/pages-test.yml
git diff --cached --quiet
if errorlevel 1 git commit -q -m "PublishWebsite"
git pull -q --rebase -X theirs --autostash
if errorlevel 1 (
  git rebase --abort 2>nul
  goto failed
)
git push -q
if errorlevel 1 goto failed
echo.
echo PUSHED. GitHub is now building the website. Wait about 3 minutes, then open the link.
start "" https://github.com/Xftab/airlume/actions
endlocal
exit /b 0
:failed
echo.
echo NOT PUBLISHED. Nothing was lost. Send Claude a screenshot of this window.
exit /b 1
