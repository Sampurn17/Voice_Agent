@echo off
echo Stopping existing Python/Uvicorn processes...
taskkill /F /IM python3.13.exe /T >nul 2>&1
taskkill /F /IM python.exe /T >nul 2>&1
timeout /t 2 /nobreak >nul

echo Starting FastAPI server on port 8000...
cd /d "%~dp0"
start "IIIT Una Voice Agent Server" python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload

echo.
echo Server starting...
echo Wait 5 seconds, then check http://localhost:8000
echo Deepgram Voice Agent WebSocket proxy active at ws://localhost:8000/ws/voice
echo.
pause
