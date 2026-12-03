@echo off
cd /d "%~dp0"
python -m prismspan.main %*
if errorlevel 1 pause
