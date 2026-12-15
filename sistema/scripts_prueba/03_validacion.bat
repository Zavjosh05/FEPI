@echo off
setlocal
chcp 65001 >nul
call "%~dp0_correr.bat" "Envio a la Direccion y validacion (un caso pasa por el aviso de faltantes)" "avanzar --hasta validada" %1
