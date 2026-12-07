@echo off
setlocal EnableExtensions
rem ===========================================================================
rem  DupPickTool - build script (Windows)
rem
rem  Usage:   Build.bat          folder build  -> dist\DupPickTool\DupPickTool.exe
rem                              (starts faster, fewer antivirus false alarms)
rem           Build.bat single   single file   -> dist\DupPickTool.exe
rem
rem  Needs Python 3.9 or newer with Tcl/Tk (the python.org installer has it).
rem  PyInstaller is installed into a private virtual environment (build\venv),
rem  nothing is installed into your system Python.
rem ===========================================================================
cd /d "%~dp0"

set "NAME=DupPickTool"
set "MODE=--onedir"
set "TARGET=dist\%NAME%\%NAME%.exe"
if /i "%~1"=="single" (
    set "MODE=--onefile"
    set "TARGET=dist\%NAME%.exe"
)

rem --- 1. find a suitable Python -------------------------------------------
set "PY="
where py >nul 2>nul
if errorlevel 1 goto :try_python
py -3 -c "import sys; sys.exit(0 if sys.version_info[:2] >= (3, 9) else 1)" >nul 2>nul
if errorlevel 1 goto :try_python
set "PY=py -3"
goto :have_python

:try_python
where python >nul 2>nul
if errorlevel 1 goto :no_python
python -c "import sys; sys.exit(0 if sys.version_info[:2] >= (3, 9) else 1)" >nul 2>nul
if errorlevel 1 goto :no_python
set "PY=python"

:have_python
%PY% -c "import tkinter, sqlite3" >nul 2>nul
if errorlevel 1 (
    echo [ERROR] This Python has no Tcl/Tk or sqlite3. Install Python from python.org
    echo         and keep "tcl/tk and IDLE" ticked in the installer.
    goto :fail
)
echo Using Python:
%PY% --version

rem --- 2. check the sources ------------------------------------------------
%PY% -m py_compile kep_osszehasonlito.py valogato.py
if errorlevel 1 (
    echo [ERROR] Syntax check failed.
    goto :fail
)

rem --- 3. private build environment ----------------------------------------
if not exist "build\venv\Scripts\python.exe" (
    echo Creating build environment...
    %PY% -m venv "build\venv"
    if errorlevel 1 goto :fail
)
set "VPY=build\venv\Scripts\python.exe"
echo Installing / updating PyInstaller...
"%VPY%" -m pip install --no-cache-dir --upgrade --quiet pip pyinstaller
if errorlevel 1 (
    echo [ERROR] Could not install PyInstaller. Check your internet connection.
    goto :fail
)

rem --- 3.5. generate version info for antivirus trust ----------------------
if not exist "build" mkdir "build"
(
echo VSVersionInfo^(
echo   ffi=FixedFileInfo^(
echo     filevers=^(1, 0, 0, 0^),
echo     prodvers=^(1, 0, 0, 0^),
echo     mask=0x3f,
echo     flags=0x0,
echo     OS=0x40004,
echo     fileType=0x1,
echo     subtype=0x0,
echo     date=^(0, 0^)
echo   ^),
echo   kids=[
echo     StringFileInfo^([
echo       StringTable^(
echo         u'040904B0',
echo         [StringStruct^(u'CompanyName', u'szabiz'^),
echo          StringStruct^(u'FileDescription', u'DupPickTool - Duplicate Picture Finder'^),
echo          StringStruct^(u'FileVersion', u'1.0.0.0'^),
echo          StringStruct^(u'InternalName', u'DupPickTool'^),
echo          StringStruct^(u'LegalCopyright', u'Copyright ^(c^) 2026 szabiz'^),
echo          StringStruct^(u'OriginalFilename', u'DupPickTool.exe'^),
echo          StringStruct^(u'ProductName', u'DupPickTool'^),
echo          StringStruct^(u'ProductVersion', u'1.0.0.0'^)]^)
echo     ]^),
echo     VarFileInfo^([VarStruct^(u'Translation', [1033, 1200]^)]^)
echo   ]
echo ^)
) > "%~dp0build\version_info.txt"

rem --- 4. build -------------------------------------------------------------
echo Building %TARGET% ...
"%VPY%" -m PyInstaller --noconfirm --clean %MODE% --windowed --noupx --name %NAME% ^
    --version-file "%~dp0build\version_info.txt" ^
    --paths . --hidden-import valogato ^
    --distpath dist --workpath build\work --specpath build ^
    kep_osszehasonlito.py
if errorlevel 1 (
    echo [ERROR] PyInstaller failed.
    goto :fail
)
if not exist "%TARGET%" (
    echo [ERROR] %TARGET% was not created.
    goto :fail
)

rem --- 5. license + readme next to the program ------------------------------
if /i "%MODE%"=="--onefile" (
    copy /y LICENSE "dist\LICENSE.txt" >nul
    copy /y README.md "dist\README.md" >nul
) else (
    copy /y LICENSE "dist\%NAME%\LICENSE.txt" >nul
    copy /y README.md "dist\%NAME%\README.md" >nul
)

echo.
echo ===========================================================
echo  DONE:  %TARGET%
echo ===========================================================
echo SHA-256 (put it into the release notes):
certutil -hashfile "%TARGET%" SHA256 | findstr /v "hash CertUtil"
echo.
if not defined NOPAUSE pause
exit /b 0

:no_python
echo [ERROR] Python 3.9 or newer was not found.
echo         Install it from https://python.org and run this script again.

:fail
echo.
echo Build FAILED.
if not defined NOPAUSE pause
exit /b 1
