@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PEG · 11 · Tres reportes de M2 validados, pago y acuse verificado" "avanzar --hasta m2_pagada" PEG
