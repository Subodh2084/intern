@echo off
cd /d "%~dp0"
echo Open http://127.0.0.1:5500 in Chrome once the server starts.
where py >nul 2>nul
if errorlevel 1 (python -m http.server 5500 --bind 127.0.0.1) else (py -m http.server 5500 --bind 127.0.0.1)
pause
