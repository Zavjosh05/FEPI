@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "MFS · 09 · Firma de contrato, contrato PSTF/carta compromiso y alta en portal" "avanzar --hasta firmada" MFS
