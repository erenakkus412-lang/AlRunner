@echo off
chcp 65001 >nul
where py >nul 2>nul && (py -3 -m pip install llama-cpp-python pyinstaller & py -3 -m PyInstaller AlExecutor.spec --noconfirm & goto bitti)
pip install llama-cpp-python pyinstaller
python -m PyInstaller AlExecutor.spec --noconfirm
:bitti
echo.
echo Bitti! dist\AlExecutor klasorune .gguf model dosyasini kopyala.
pause
