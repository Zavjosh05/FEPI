@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "MFS · 03 · Enviar a Direccion y validar expediente" "avanzar --hasta validada" MFS
