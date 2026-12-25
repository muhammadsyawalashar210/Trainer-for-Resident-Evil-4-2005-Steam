@echo off
setlocal
cd /d "%~dp0"
if exist "dist\RE4Trainer" rmdir /s /q "dist\RE4Trainer" || goto :err
python -m pip install pymem PySide6 PySide6-Fluent-Widgets pyinstaller || goto :err
python -m PyInstaller --noconfirm --clean RE4Trainer.spec || goto :err
echo Selesai: dist\RE4Trainer.exe
pause
endlocal
exit /b 0
:err
echo Build gagal, salin pesan error di atas.
pause
endlocal
exit /b 1
