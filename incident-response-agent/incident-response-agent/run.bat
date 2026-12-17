@echo off
cd /d "%~dp0"
if not exist .venv312 py -3.12 -m venv .venv312
.venv312\Scripts\python.exe -m pip install -q -r requirements.txt || (pause & exit /b 1)
start "Band agent" cmd /k .venv312\Scripts\python.exe band_agent.py
start "" http://127.0.0.1:8001
.venv312\Scripts\python.exe -m uvicorn web:app --port 8001
pause
