@echo off
title EchoSense LIVE
echo Starting EchoSense...
powershell.exe -ExecutionPolicy Bypass -File "%~dp0run_live.ps1"
pause
