@echo off
setlocal
chcp 65001 >nul
call "%~dp0_correr.bat" "Cargar los cinco casos desde el registro (CC, MFS, PS, RHF, PSA y PEG), recien recibidos en la ventanilla" "cargar --inicio" %1
