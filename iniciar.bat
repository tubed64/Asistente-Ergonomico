@echo off
rem Abre el Asistente Ergonomico sin terminal. Doble clic para usarlo.
cd /d "%~dp0"
set PYW=
if exist ".venv\Scripts\pythonw.exe" set PYW=.venv\Scripts\pythonw.exe
if not defined PYW if exist "..\.venv\Scripts\pythonw.exe" set PYW=..\.venv\Scripts\pythonw.exe
if not defined PYW (
    echo No se encontro el entorno virtual .venv. Sigue la instalacion del README.
    pause
    exit /b 1
)
start "" "%PYW%" gui.py
