@echo off
setlocal
chcp 65001 >nul
call "%~dp0_correr.bat" "Comite: sesion de aprobacion con acta" "avanzar --hasta comite" %1
