@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "MFS · 10 · Pago de M1 (70%% ETF / 50%% FSC)" "avanzar --hasta pagada" MFS
