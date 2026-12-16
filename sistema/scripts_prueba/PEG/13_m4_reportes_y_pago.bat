@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PEG · 13 · Tres reportes de M4 validados, pago y acuse verificado" "avanzar --hasta m4_pagada" PEG
