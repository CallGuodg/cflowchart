@echo off
rem ===================================================================
rem  cflowchart - start the web UI without the .exe
rem
rem  Why this exists: Windows Smart App Control (and WDAC / AppLocker)
rem  blocks unsigned executables at kernel level, including binaries
rem  compiled on the very same machine. There is no exclusion list.
rem  Running the same code through Python is not affected.
rem
rem  This launcher works from three layouts, in order:
rem    1. cflowchart of this exact version already installed
rem    2. a cflowchart-*.whl sitting next to this file
rem    3. a source tree (..\src\cflowchart or .\src\cflowchart)
rem
rem  Note: keep this file pure ASCII. cmd.exe renders non-ASCII batch
rem  files with the console codepage and will garble them.
rem ===================================================================
setlocal enabledelayedexpansion
title cflowchart web UI
cd /d "%~dp0"

set "WANT=__WANT_VERSION__"

rem Inherited PYTHONPATH would make the "is it installed?" checks below lie.
set "PYTHONPATH="

echo ============================================
echo   cflowchart  -  flowchart web UI
echo ============================================
echo.

set "PY="
py -3 --version >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if not defined PY (
    python --version >nul 2>nul
    if not errorlevel 1 set "PY=python"
)
if not defined PY goto :nopython
echo Using interpreter: %PY%

rem ---- 1. this exact version already installed? ---------------------
%PY% -c "import cflowchart,sys;sys.exit(0 if getattr(cflowchart,'__version__','')=='%WANT%' else 1)" >nul 2>nul
if not errorlevel 1 goto :run

rem ---- 2. install the wheel shipped alongside this script -----------
rem `for %%f in (pattern)` yields the literal pattern when nothing matches,
rem so test with `if exist` (which honours wildcards) before looping.
set "WHL="
if exist "%~dp0cflowchart-*.whl" for %%f in ("%~dp0cflowchart-*.whl") do set "WHL=%%~ff"
if defined WHL (
    echo Installing !WHL! ...
    %PY% -m pip install --user --quiet --upgrade --no-warn-script-location "!WHL!"
    rem Import, not version, decides here: an unrelated older copy in
    rem site-packages must not send us down the source-tree branch.
    %PY% -c "import cflowchart" >nul 2>nul
    if not errorlevel 1 goto :run
    echo [warn] the wheel did not make cflowchart importable, trying the source tree.
)

rem ---- 3. source tree next to this script ---------------------------
set "SRCPATH="
if exist "%~dp0..\src\cflowchart\cli.py" set "SRCPATH=%~dp0..\src"
if exist "%~dp0src\cflowchart\cli.py" set "SRCPATH=%~dp0src"
if defined SRCPATH (
    set "PYTHONPATH=!SRCPATH!"
    echo Using source tree: !SRCPATH!
    goto :run
)

echo [error] No cflowchart package and no source tree found.
echo         Put this .bat next to cflowchart-*.whl and try again.
echo.
pause
exit /b 1

:run
echo.
echo Serving now - the address is printed below, the browser opens itself.
echo Close this window to stop the server.
echo.
%PY% -m cflowchart.cli serve %*
echo.
echo Server stopped.
pause
exit /b 0

:nopython
echo.
echo [error] Python 3.10+ was not found.
echo.
echo   1. Install it: https://www.python.org/downloads/
echo      Tick "Add python.exe to PATH" during setup.
echo   2. Or skip Python entirely: open demo\protection_v2.html
echo      (a self-contained example, no install needed).
echo.
pause
exit /b 1
