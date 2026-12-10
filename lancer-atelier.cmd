@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0scripts\demarrer-atelier.ps1" %*
if errorlevel 1 (
  echo Demarrage interrompu. Consultez le message et docs\KIT-A5.md.
  pause
)
