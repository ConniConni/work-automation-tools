@echo off
setlocal
rem Double-click to run interactively, or drop a folder onto this file to use it as the top folder.
rem Set MAKE_DIRS_NO_PAUSE=1 to skip the final pause (used by automated tests).

where py >nul 2>nul
if %errorlevel%==0 (
    py -3 "%~dp0make_dirs.py" %*
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo Python was not found. Please install Python 3 from https://www.python.org/
        set RC=1
        goto :end
    )
    python "%~dp0make_dirs.py" %*
)
set RC=%errorlevel%

:end
if not defined MAKE_DIRS_NO_PAUSE (
    echo.
    pause
)
exit /b %RC%
