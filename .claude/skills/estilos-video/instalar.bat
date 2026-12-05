@echo off
chcp 65001 >nul
REM Instala la skill "estilos-video" para Claude Code en este PC (para todos tus proyectos).
cd /d "%~dp0"
set "DEST=%USERPROFILE%\.claude\skills\estilos-video"
echo Copiando la skill a %DEST% ...
if not exist "%DEST%" mkdir "%DEST%"
xcopy /E /I /Y "%~dp0." "%DEST%" >nul
where ffmpeg >nul 2>nul || (echo Instalando ffmpeg... & winget install -e --id Gyan.FFmpeg --accept-package-agreements --accept-source-agreements)
where python >nul 2>nul || (echo Instala Python desde https://www.python.org/downloads/ marcando "Add python.exe to PATH" & pause & exit /b)
echo Instalando faster-whisper para los subtitulos automaticos...
python -m pip install -q -U faster-whisper
echo.
echo Listo. Abre Claude Code y pidele por ejemplo: "ponle subtitulos estilo hormozi a mi video.mp4"
echo (Cierra y vuelve a abrir la terminal si ffmpeg se acaba de instalar.)
pause
