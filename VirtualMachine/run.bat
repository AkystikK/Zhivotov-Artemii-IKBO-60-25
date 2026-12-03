@echo off
python -B -X utf8 "%~dp0src\assembler.py" %*
exit /b %errorlevel%
