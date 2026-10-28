@echo off
title PYRO - Thermal Intelligence
echo ========================================================
echo   PYRO - Thermal Intelligence Platform (God Mode)
echo ========================================================
echo.

echo Starting Backend Server (FastAPI on http://127.0.0.1:8000)...
start "PYRO Backend" cmd /k "d:\Pyro-AI\venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload"

echo Starting Frontend Server (Vite on http://localhost:5173)...
start "PYRO Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo Both servers started!
echo Open your browser at: http://localhost:5173
echo API Docs: http://127.0.0.1:8000/docs
echo ========================================================
pause
