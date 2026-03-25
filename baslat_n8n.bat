@echo off
title n8n - SaaS Factory
echo.
echo  ============================================
echo    n8n SaaS Factory baslatiliyor...
echo    Tarayici: http://localhost:5678
echo  ============================================
echo.

:: Set Anthropic API key for n8n workflows
for /f "tokens=2 delims==" %%A in ('type "%~dp0.env" ^| findstr "ANTHROPIC_API_KEY"') do (
    set ANTHROPIC_API_KEY=%%A
)

:: Start n8n
npx n8n start

pause
