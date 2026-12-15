@echo off
setlocal
chcp 65001 >nul
call "%~dp0_correr.bat" "Primer pago (y en PEG: primer reporte, acuse y verificacion de envio/recepcion del pago)" "avanzar --hasta pagada" %1
