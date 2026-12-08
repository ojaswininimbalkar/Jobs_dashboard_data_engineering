@echo off
rem Starts the Jobs Apply web app and opens it in your browser.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Setting up virtual environment...
  "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" -m venv .venv
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)
".venv\Scripts\python.exe" app.py
