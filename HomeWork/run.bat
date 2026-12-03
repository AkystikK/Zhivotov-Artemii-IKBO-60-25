@echo off
python -B -X utf8 "%~dp0src\main.py"
exit /b %errorlevel%
