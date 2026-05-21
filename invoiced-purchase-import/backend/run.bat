@echo off
echo Starting Invoiced Purchase Import Backend...
cd /d %~dp0
python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
pause