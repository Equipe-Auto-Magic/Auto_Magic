@echo off
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo Python nao foi encontrado no PATH.
    pause
    exit /b 1
)

python -c "import pygame" >nul 2>nul
if errorlevel 1 (
    echo Pygame-CE nao foi encontrado. Instale-o com:
    echo python -m pip install pygame-ce
    pause
    exit /b 1
)

python main.py
if errorlevel 1 pause
