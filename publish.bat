@echo off
cd /d "%~dp0"
title SnapShop - push to GitHub
powershell -NoProfile -Command "cmd /c 'publish-steps.bat 2>&1' | Tee-Object -FilePath publish-log.txt"
echo.
echo Done. If a sign-in window appeared, sign in as gorchevkim-web.
pause
