@echo off
chcp 65001 >nul
title CarPlug Studio - viele Videos am Stueck
cd /d "%~dp0"
if not exist ".venv\carplug-v2.txt" (
    echo Bitte zuerst CarPlug-Studio-Installieren.bat ausfuehren.
    pause
    exit /b 1
)
set /p ANZAHL="Wie viele Videos sollen erstellt werden? (z. B. 50): "
set /p WUNSCH="Wuensche (optional, z. B. kurz und warnend) - einfach Enter fuer keine: "
".venv\Scripts\python.exe" -m studio.cli %ANZAHL% --wunsch "%WUNSCH%"
echo.
echo Fertig. Alle Videos liegen im Ordner "ausgabe".
pause
