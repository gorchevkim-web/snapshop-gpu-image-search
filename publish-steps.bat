@echo off
cd /d "%~dp0"
if not exist .git git init -b main
git add -A
git status --short
git commit -m "SnapShop: search a shop by photo (CLIP embeddings built on a GPU)"
git remote remove origin 2>nul
git remote add origin https://github.com/gorchevkim-web/snapshop-gpu-image-search.git
git branch -M main
git push -u origin main
echo === finished ===
