@echo off
setlocal
chcp 65001 >nul
title CarPlug Studio - Installation
color 0C
cd /d "%~dp0"

echo.
echo  ==============================================
echo     CarPlug Studio wird eingerichtet
echo     Beim ersten Mal ca. 6 GB Download, 15-40 Minuten.
echo  ==============================================
echo.

rem ---------- 1. Python 3.12 finden oder installieren ----------
echo [1/5] Suche Python 3.12...
set "PYEXE="
py -3.12 --version >nul 2>&1
if not errorlevel 1 for /f "delims=" %%i in ('py -3.12 -c "import sys;print(sys.executable)"') do set "PYEXE=%%i"
if not defined PYEXE if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PYEXE (
    echo       Python 3.12 nicht gefunden - wird jetzt installiert...
    winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements
    if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
)
if not defined PYEXE goto :nopython
echo       OK: %PYEXE%

rem ---------- 2. Umgebung anlegen (alte Version wird ersetzt) ----------
echo [2/5] Lege Programm-Umgebung an...
if exist ".venv-klon" (
    echo       Entferne alte Stimmen-Klon-Umgebung...
    rmdir /s /q ".venv-klon"
)
if exist ".venv\Scripts\python.exe" if not exist ".venv\carplug-v2.txt" (
    echo       Entferne alte Programm-Version...
    rmdir /s /q ".venv"
)
if not exist ".venv\Scripts\python.exe" "%PYEXE%" -m venv .venv
if errorlevel 1 goto :fail

rem ---------- 3. Grafikkarte? Dann die schnelle Version ----------
echo [3/5] Installiere Pakete (das dauert etwas)...
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
where nvidia-smi >nul 2>&1
if not errorlevel 1 (
    echo       NVIDIA-Grafikkarte gefunden - installiere die schnelle GPU-Version...
    ".venv\Scripts\python.exe" -m pip install torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cu124
    if errorlevel 1 echo       Hinweis: GPU-Version fehlgeschlagen, nutze die normale Version.
) else (
    echo       Keine NVIDIA-Grafikkarte gefunden - laeuft auf dem Prozessor ^(langsamer, aber funktioniert^).
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :fail
echo v2> ".venv\carplug-v2.txt"

rem ---------- 4. KI-Modelle vorab laden + Stimme aus dem Ordner "stimmen" ----------
echo [4/5] Lade KI-Modelle (einmalig, ca. 4 GB)...
".venv\Scripts\python.exe" -m studio.setup --models
if errorlevel 1 echo       Hinweis: Modelle werden spaeter beim ersten Video geladen.

rem ---------- 5. Desktop-Verknuepfung ----------
echo [5/5] Erstelle Desktop-Verknuepfung...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\CarPlug Studio.lnk'); $s.TargetPath='%~dp0CarPlug-Studio-Starten.bat'; $s.WorkingDirectory='%~dp0'; $s.IconLocation='%~dp0assets\carplug.ico'; $s.Save()"

echo.
echo  Fertig! Ab jetzt startest du CarPlug Studio ueber das Symbol auf dem Desktop.
echo  Es startet jetzt automatisch...
echo.
call "%~dp0CarPlug-Studio-Starten.bat"
exit /b 0

:nopython
echo.
echo  Python konnte nicht automatisch installiert werden.
echo  Bitte installiere Python 3.12 von https://www.python.org/downloads/
echo  (Haken bei "Add python.exe to PATH" setzen) und starte diese Datei erneut.
pause
exit /b 1

:fail
echo.
echo  Bei der Installation ist ein Fehler aufgetreten (siehe oben).
echo  Pruefe deine Internetverbindung und starte diese Datei erneut.
pause
exit /b 1
