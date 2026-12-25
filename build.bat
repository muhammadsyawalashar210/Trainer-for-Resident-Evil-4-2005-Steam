@echo off
cd /d "%~dp0"
python -m pip install pymem PySide6 PySide6-Fluent-Widgets pyinstaller || goto :err
python -m PyInstaller --noconfirm --onedir --windowed --name RE4Trainer --collect-all qfluentwidgets re4_trainer.py || goto :err
echo Selesai: dist\RE4Trainer\RE4Trainer.exe
pause
exit /b 0
:err
echo Build gagal, salin pesan error di atas.
pause
