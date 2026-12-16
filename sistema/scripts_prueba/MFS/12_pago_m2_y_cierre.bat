@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "MFS · 12 · Pago de M2 y cierre del ejercicio" "avanzar --hasta cerrada" MFS
