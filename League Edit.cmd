@echo off
setlocal
"%~dp0.league-env\Scripts\python.exe" "%~dp0LeagueTools\run.py" %*
if errorlevel 1 (
 echo Could not finish. See details above.
 pause
 exit /b 1
)
echo Draft ready. Save edits under a new name in Shotcut.
pause
