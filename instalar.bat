@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul && (py -3 instalar.py %* & goto fim)
where python >nul 2>nul && (python instalar.py %* & goto fim)
echo Python 3 nao encontrado. Instale em https://www.python.org/downloads/ (marque "Add python.exe to PATH") e rode de novo.
:fim
pause
