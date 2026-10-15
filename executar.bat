@echo off
REM Abre o EditePDF. Passe um arquivo como argumento para abri-lo direto:
REM     executar.bat contrato.pdf
cd /d "%~dp0"
python "%~dp0main.py" %*
if errorlevel 1 pause