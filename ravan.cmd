@echo off
rem The ravan command: ravan init | ravan | ravan update | ravan agents | ravan help
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\ravan.ps1" %*
