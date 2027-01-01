@echo off
chcp 65001 >nul
title 守夜
cd /d "%~dp0"
start "" /min cmd /c "timeout /t 4 >nul & start http://127.0.0.1:8990"
node "脚本\守夜.mjs"
pause
