@echo off
setlocal
set "KIT_PYTHONW=%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe"
if not exist "%KIT_PYTHONW%" (
    echo Nao encontrei o Python 3.12 do Kit Cortes.
    pause
    exit /b 1
)
start "Preparar Cortes" "%KIT_PYTHONW%" "%~dp0scripts\janela_preparar.py" %*
