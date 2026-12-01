@echo off
rem Doble clic para quitar los accesos de planos2md.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0desinstalar.ps1" %*
pause
