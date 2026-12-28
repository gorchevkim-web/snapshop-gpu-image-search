@echo off
cd /d "%~dp0"
title SnapShop launcher
echo Starting the API. The AI model takes 10-60 seconds to load...
start "SnapShop API" cmd /k run-api.bat
echo Waiting until the API is ready (up to 2 minutes)...
powershell -NoProfile -Command "$ok=$false; for($i=0;$i -lt 120;$i++){ try { Invoke-RestMethod http://127.0.0.1:8000/api/health -TimeoutSec 2 | Out-Null; $ok=$true; break } catch { Start-Sleep -Seconds 1 } }; if($ok){ exit 0 } else { exit 1 }"
if errorlevel 1 goto failed
echo API is ready. Starting the website...
start "SnapShop Website" cmd /k run-web.bat
exit /b 0

:failed
echo.
echo The API did not get ready in 2 minutes. Look at the "SnapShop API" window for red error text.
pause
