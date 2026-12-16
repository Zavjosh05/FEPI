@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "CC · 10 · Pago de M1 (100%% hasta 5 ha; 70%% arriba de 5 ha)" "avanzar --hasta pagada" CC
