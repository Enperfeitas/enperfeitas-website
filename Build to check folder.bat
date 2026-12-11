@echo off
rem Builds the whole site into the "_check-build" folder only. The live pages are not touched.
rem Used to take finished parts (such as the legal pages) without publishing unfinished work.
cd /d "%~dp0"
set "ENPERFEITAS_DIST=%~dp0_check-build"
"%USERPROFILE%\Documents\VibeCoding\enperfeitas-dashboard\.venv\Scripts\python.exe" build.py
if errorlevel 1 (echo. & echo Something went wrong. Copy the text above and send it to Claude.) else (echo. & echo Done. Tell Claude it is built.)
pause
