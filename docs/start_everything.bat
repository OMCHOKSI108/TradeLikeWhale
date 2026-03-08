
@echo off
echo Starting XM Trading Bot System...
echo =================================

:: Start Backend in new window
start "XM Backend API" call start_server.bat

:: Start Frontend in new window
cd frontend
echo Starting React Frontend...
start "XM Admin Panel" cmd /c "npm run dev"

echo.
echo =================================
echo System Starting...
echo Backend API: http://localhost:8000
echo Frontend UI: http://localhost:5173
echo.
echo Please allow a moment for servers to initialize.
echo =================================
pause
