@echo off
cd /d "%~dp0"
title GPU Image Search Shop - API
echo Starting the API at http://localhost:8000
echo Wait for the line "Application startup complete", then open http://localhost:8000/docs
echo To stop the API press Ctrl+C in this window.
echo.
.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
pause
