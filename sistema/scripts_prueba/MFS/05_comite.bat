@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "MFS · 05 · Sesion y acta del Comite de Evaluacion" "avanzar --hasta comite" MFS
