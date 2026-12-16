@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "MFS · 01 · Cargar los 5 casos desde el registro en ventanilla" "cargar --inicio" MFS
