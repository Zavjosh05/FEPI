@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PEG · 02 · Enviar a Direccion de Proteccion Forestal y validar" "avanzar --hasta validada" PEG
