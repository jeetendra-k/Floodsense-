@echo off
setlocal
set "PROJECT=%~dp0project\Aurora_FloodSafe.blend"
if defined BLENDER_PATH if exist "%BLENDER_PATH%" goto custom
set "BLENDER_PATH=%~dp0blender\blender.exe"
if exist "%BLENDER_PATH%" goto custom
set "BLENDER_PATH=%ProgramFiles%\Blender Foundation\Blender 4.5\blender.exe"
if exist "%BLENDER_PATH%" goto custom
where blender.exe >nul 2>nul
if errorlevel 1 goto missing
start "" blender.exe "%PROJECT%"
exit /b 0
:custom
start "" "%BLENDER_PATH%" "%PROJECT%"
exit /b 0
:missing
echo Install Blender 4.5 LTS or newer, or open project\Aurora_FloodSafe.blend manually.
echo For a portable Blender installation, set BLENDER_PATH to the full blender.exe path.
pause
exit /b 1
