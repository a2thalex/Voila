@echo off
cd /d "%~dp0"
pip install -r requirements.txt
pip install pyinstaller
pyinstaller --name "VOILA" --windowed --onefile --icon=voila/resources/icon.ico main.py
echo.
echo Build complete! Check dist/VOILA.exe
pause
