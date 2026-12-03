@echo off
rem Double-click to start RAVAN AI. Keep this window open while you use it; close it to stop.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start.ps1" -Open
pause
