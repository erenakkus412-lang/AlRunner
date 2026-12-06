@echo off
chcp 65001 >nul
pip install llama-cpp-python pyinstaller
pyinstaller AlExecutor.spec --noconfirm
echo.
echo Bitti! dist\AlExecutor klasorune .gguf model dosyasini kopyala.
pause
