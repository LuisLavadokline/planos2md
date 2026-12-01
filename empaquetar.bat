@echo off
rem Doble clic para crear un .zip del proyecto y llevarlo a otra computadora (queda en la carpeta dist).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0empaquetar.ps1" %*
pause
