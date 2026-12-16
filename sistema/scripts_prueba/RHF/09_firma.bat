@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "RHF · 09 · Firma de contrato y alta en portal" "avanzar --hasta firmada" RHF
