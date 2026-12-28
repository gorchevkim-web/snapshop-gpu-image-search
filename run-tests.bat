@echo off
cd /d "%~dp0"
title SnapShop - run the tests
echo Installing the test tools and running the tests. This takes about a minute...
echo.
powershell -NoProfile -Command "cmd /c 'run-tests-steps.bat 2>&1' | Tee-Object -FilePath tests-log.txt"
echo.
echo Done. Send me the file tests-log.txt (or a screenshot of this window).
pause
