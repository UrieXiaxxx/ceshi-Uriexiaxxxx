@echo off
echo Installing backend dependencies...
cd /d %~dp0backend
pip install -r requirements.txt
echo Starting backend server...
call run.bat
pause