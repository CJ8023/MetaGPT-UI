@echo off
echo ========================================
echo   MetaGPT Web UI - Starting...
echo ========================================
echo.

cd /d "%~dp0"

echo Activating virtual environment...
call C:\Users\Cc_cJ\Desktop\metagpt_env\Scripts\activate.bat

echo.
echo Starting Chainlit UI...
echo Open http://localhost:8000 in your browser
echo.

chainlit run app.py --port 8000

pause
