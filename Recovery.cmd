@echo off
setlocal
"%~dp0runtime\python.exe" "%~dp0web\launcher.py" --recover
echo.
pause
