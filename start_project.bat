@echo off
chcp 65001 >nul
echo Starting podcast system...

echo Starting backend API server...
start "Backend API" cmd /k "python backend\api\main.py"

echo Waiting for backend API server to start...
:wait_loop
echo Checking backend API server status...
curl -s http://localhost:5000/health >nul 2>&1
if %errorlevel% equ 0 (
    echo Backend API server is ready!
    goto start_frontend
)
echo Backend API server not ready yet, waiting...
timeout /t 3 /nobreak >nul
goto wait_loop

:start_frontend
echo Starting frontend development server...
start "Frontend" cmd /k "cd frontend && npm start"

echo System startup complete!
echo Backend API: http://localhost:5000
echo Frontend App: http://localhost:3000
pause
