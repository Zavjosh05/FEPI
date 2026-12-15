@echo off
setlocal
chcp 65001 >nul
call "%~dp0_correr.bat" "Entrega, verificacion, pagos restantes (en PEG: reportes, acuses y pagos verificados) y cierre del expediente" "avanzar --hasta cerrada" %1
