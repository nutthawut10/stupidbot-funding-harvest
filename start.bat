@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Starting StupidBot Funding Harvest v1.1.0...
python launcher.py %*
pause
