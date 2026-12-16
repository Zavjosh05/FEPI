@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PSA · 12 · Cheque de M2 y cierre del ejercicio" "avanzar --hasta cerrada" PSA
