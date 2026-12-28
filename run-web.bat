@echo off
cd /d "%~dp0web"
title SnapShop - website
if not exist node_modules call npm install
echo.
echo Starting the website. Your browser should open http://localhost:5173
echo To stop it press Ctrl+C in this window.
call npm run dev -- --open
pause
