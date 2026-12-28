@echo off
cd /d "%~dp0"
title Step 9 - set up Python for the GPU image search shop
echo This installs the AI libraries. It can take 5-10 minutes. Please wait...
echo.
powershell -NoProfile -Command "cmd /c 'setup-steps.bat 2>&1' | Tee-Object -FilePath setup-log.txt"
echo.
echo Done. Send me the file setup-log.txt (or a screenshot of this window).
pause
