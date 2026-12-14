@echo off
cd /d "%~dp0"
python -X utf8 -B start.py private
if errorlevel 1 pause
