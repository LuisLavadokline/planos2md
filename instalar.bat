@echo off
rem Doble clic para instalar planos2md (usa instalar.ps1 de esta misma carpeta).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalar.ps1" %*
pause
