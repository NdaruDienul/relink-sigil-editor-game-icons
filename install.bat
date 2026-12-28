@echo off
setlocal
title Relink Sigil Editor - install
cd /d "%~dp0"
if not exist "relink\ui.py" goto notextracted

rem Python does not have to be installed. The official portable Python 3.11.9 (17 MB, from the
rem Python Software Foundation on nuget.org) is used for the build only and removed afterwards.
rem Nothing is installed in Windows and PATH is not changed.
set "PYURL=https://www.nuget.org/api/v2/package/python/3.11.9"
set "PYSHA=9283876d58c017e0e846f95b490da3bca0fc0a6ee1134b2870677cfb7eec3c67"
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONNOUSERSITE=1"
set "SYS=%SystemRoot%\System32"

rem Built in a short temporary path: long paths break the installation of PySide6.
set "B=%TEMP%\relink-sigil-build"
if exist "%B%" rmdir /s /q "%B%"
mkdir "%B%" || goto failed

echo Building Relink Sigil Editor on this PC. This takes a few minutes.
echo You need an internet connection. Please leave this window open.
echo.
echo [1/4] Downloading portable Python
"%SYS%\curl.exe" -fsSL --retry 3 -o "%B%\python.zip" "%PYURL%" || goto nointernet
"%SYS%\certutil.exe" -hashfile "%B%\python.zip" SHA256 | "%SYS%\findstr.exe" /i /c:"%PYSHA%" >nul || goto badfile
mkdir "%B%\python" || goto failed
"%SYS%\tar.exe" -xf "%B%\python.zip" -C "%B%\python" || goto failed
"%B%\python\tools\python.exe" -m venv "%B%\env" 2>nul || goto failed

echo [2/4] Downloading PySide6 and PyInstaller
"%B%\env\Scripts\python.exe" -m pip --isolated install --disable-pip-version-check --retries 5 -q -r requirements.txt || goto nointernet

echo [3/4] Building the exe from the code in the relink folder
"%B%\env\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed --onedir --log-level ERROR --name "Relink Sigil Editor" --icon "%~dp0data\ikon.ico" --paths "%~dp0relink" --distpath "%B%\dist" --workpath "%B%\work" --specpath "%B%" relink\ui.py >"%B%\build.log" 2>&1 || goto buildfailed

echo [4/4] Copying files to the App folder
"%SYS%\xcopy.exe" /e /i /y /q "%B%\dist\Relink Sigil Editor" "App" >nul || goto copyfailed
"%SYS%\xcopy.exe" /e /i /y /q data "App\data" >nul || goto copyfailed
"%SYS%\xcopy.exe" /e /i /y /q paket "App\paket" >nul || goto copyfailed
"%SYS%\xcopy.exe" /e /i /y /q licenses "App\licenses" >nul || goto copyfailed
rmdir /s /q "%B%"
echo.
echo Done. Open "App\Relink Sigil Editor.exe" to start.
if "%~1"=="/quiet" exit /b 0
start "" "%SystemRoot%\explorer.exe" "%~dp0App"
pause
exit /b 0

:notextracted
echo Please extract the whole zip into a folder first, then run install.bat again.
goto bad
:nointernet
echo.
echo The download failed. Check your internet connection, then run install.bat again.
goto bad
:badfile
echo.
echo The downloaded Python file is not the expected one, so it was not used.
echo Run install.bat again. If it keeps happening, report it.
goto bad
:buildfailed
type "%B%\build.log"
echo.
echo The build failed. Send a screenshot of this window when you report it.
goto bad
:copyfailed
echo.
echo Could not copy the files. Close the app if it is open, then run install.bat again.
goto bad
:failed
echo.
echo Something went wrong, see the message above. Then run install.bat again.
:bad
if not "%~1"=="/quiet" pause
exit /b 1
