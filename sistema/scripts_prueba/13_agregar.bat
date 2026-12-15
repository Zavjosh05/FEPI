@echo off
setlocal
chcp 65001 >nul
set "CUANTAS=2"
set /p "CUANTAS=Cuantas solicitudes por programa (1 a 10; Enter = 2): "
set "DESTINO=factible"
set /p "DESTINO=Hasta donde llegan (factible, tecnico_no, juridico_no, validada, faltantes; Enter = factible): "
call "%~dp0_correr.bat" "Agregar solicitudes" "agregar --cuantas %CUANTAS% --destino %DESTINO%" %1
