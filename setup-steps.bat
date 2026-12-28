@echo off
cd /d "%~dp0"
echo === Step 9: set up Python environment ===
python --version
if not exist .venv python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip --progress-bar off
.venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu --progress-bar off
.venv\Scripts\python.exe -m pip install transformers pillow numpy fastapi uvicorn python-multipart --progress-bar off
echo.
echo === Check: CLIP on this PC vs the Colab GPU numbers ===
.venv\Scripts\python.exe check_clip.py
echo === finished ===
