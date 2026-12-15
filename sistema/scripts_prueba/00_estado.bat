@echo off
setlocal
chcp 65001 >nul
call "%~dp0_correr.bat" "Estado de las solicitudes del escenario" "estado" %1
