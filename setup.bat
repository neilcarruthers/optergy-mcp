@echo off
rem Create .venv, install pinned packages, run the offline tests.
cd /d %~dp0
where py >nul 2>nul && (py -3 -m venv .venv) || (python -m venv .venv)
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pytest -q
if not exist config.yaml copy config.example.yaml config.yaml && echo Created config.yaml - edit it before starting.
pause
