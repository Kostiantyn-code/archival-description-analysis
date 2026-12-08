@echo off
setlocal
cd /d "%~dp0"

set "ARCHIVAL_PYTHON_DIR=%LOCALAPPDATA%\Programs\Python\Python313"
call :find_python
if not defined PYTHON_EXE goto :missing_python

:run_analysis
if not exist "input\" mkdir "input"
dir /b /a-d "input\*.xlsx" >nul 2>&1
if errorlevel 1 (
    echo No XLSX workbooks found in input.
    echo Copy one or more XLSX files into the input folder and run again.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating a local Python environment...
    "%PYTHON_EXE%" %PYTHON_ARGS% -m venv .venv
    if errorlevel 1 goto :error

    echo Installing required packages...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    if errorlevel 1 goto :error
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto :error
)

echo Starting the analysis...
".venv\Scripts\python.exe" fond_analysis.py
if errorlevel 1 goto :error

echo.
echo Analysis completed successfully.
pause
exit /b 0

:missing_python
echo Python 3.12 or newer was not found.
choice /c YN /n /m "Install Python 3.13 for your Windows account now? [Y/N] "
if errorlevel 2 exit /b 1
if not errorlevel 1 exit /b 1

where winget >nul 2>&1
if errorlevel 1 goto :manual_install
echo Installing Python for the current user with WinGet...
winget install --id Python.Python.3.13 --exact --source winget --scope user --location "%ARCHIVAL_PYTHON_DIR%" --silent
if errorlevel 1 goto :manual_install
call :find_python
if defined PYTHON_EXE goto :run_analysis

:manual_install
echo Automatic setup is unavailable. Install Python 3.12 or newer from the official site.
echo Enable Add Python to PATH if offered, then run run.bat again.
start "" "https://www.python.org/downloads/windows/"
pause
exit /b 1

:find_python
set "PYTHON_EXE="
set "PYTHON_ARGS="
py -3 -c "import sys; sys.exit(sys.version_info < (3, 12))" >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_EXE=py"
    set "PYTHON_ARGS=-3"
    exit /b 0
)
python -c "import sys; sys.exit(sys.version_info < (3, 12))" >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_EXE=python"
    exit /b 0
)
"%ARCHIVAL_PYTHON_DIR%\python.exe" -c "import sys; sys.exit(sys.version_info < (3, 12))" >nul 2>&1
if not errorlevel 1 set "PYTHON_EXE=%ARCHIVAL_PYTHON_DIR%\python.exe"
exit /b 0

:error
echo.
echo The script stopped with an error. Review the message above.
pause
exit /b 1
