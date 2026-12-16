@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PSA · 03 · Enviar a Direccion y validar expediente" "avanzar --hasta validada" PSA
