@echo off
chcp 65001 >nul
title CarPlug Voice-Over
cd /d "%~dp0"
if not exist ".venv\carplug-v3.txt" (
    echo Bitte zuerst CarPlug-Studio-Installieren.bat ausfuehren.
    pause
    exit /b 1
)
echo.
echo  Voice-Over-Fenster laeuft: http://127.0.0.1:7861
echo  Dieses Fenster offen lassen - Schliessen beendet das Programm.
echo.
".venv\Scripts\python.exe" sprecher.py
pause
