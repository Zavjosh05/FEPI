@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "CC · 12 · Pago de M2 (si aplica) y cierre del ejercicio" "avanzar --hasta cerrada" CC
