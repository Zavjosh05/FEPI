@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PEG · 12 · Tres reportes de M3 validados, pago y acuse verificado" "avanzar --hasta m3_pagada" PEG
