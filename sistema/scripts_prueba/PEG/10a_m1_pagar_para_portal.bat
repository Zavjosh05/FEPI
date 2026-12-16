@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PEG · 10a · Pagar M1 dejando acuse pendiente de confirmar en el portal" "avanzar --hasta m1_pagada_sin_acuse" PEG
