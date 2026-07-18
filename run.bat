@echo off
REM Lanza Agente BI (web) saltando la politica de ejecucion de PowerShell.
REM Doble clic, o desde la terminal:  run.bat  (o  run.bat 8502)
set PORT=%1
if "%PORT%"=="" set PORT=8501
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -Port %PORT%
