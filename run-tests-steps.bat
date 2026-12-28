@echo off
cd /d "%~dp0"
echo === Install test tools ===
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt --progress-bar off
echo.
echo === Run the tests ===
.venv\Scripts\python.exe -m pytest
echo === finished ===
