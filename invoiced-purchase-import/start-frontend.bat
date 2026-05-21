@echo off
echo Installing frontend dependencies...
cd /d %~dp0frontend
call npm install
echo Starting frontend dev server...
call npm run dev
pause