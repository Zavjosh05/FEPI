@echo off
setlocal
chcp 65001 >nul
call "%~dp0_correr.bat" "Entrega, verificacion, segundo pago y cierre del expediente" "avanzar --hasta cerrada" %1
