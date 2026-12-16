@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PS · 13 · Segunda ministracion (M2) y cierre del ejercicio" "avanzar --hasta cerrada" PS
