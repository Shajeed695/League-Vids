@echo off
setlocal
"%~dp0.league-env\Scripts\python.exe" "%~dp0LeagueTools\run.py" %*
if errorlevel 1 (
 echo Could not finish. See details above.
 pause
 exit /b 1
)
echo Finished. Check Edits\League for the MP4 and review notes.
pause
