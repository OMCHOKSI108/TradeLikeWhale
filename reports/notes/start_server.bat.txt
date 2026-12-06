
@echo off
cd /d "%~dp0"
call venv\Scripts\activate
echo Starting FastAPI Server...
echo Admin Panel: frontend/index.html
python server/app.py
pause
