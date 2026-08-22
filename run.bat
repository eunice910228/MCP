@echo off
chcp 65001 > nul
title MCP Agent

echo ============================================
echo  MCP AI Agent - Windows Launcher
echo ============================================
echo.

cd /d "%~dp0"

echo [1/2] 啟動 MCP Server（背景視窗）...
start "MCP Server" /MIN cmd /c "uvicorn mcp_server.server:app --host 0.0.0.0 --port 8000 --loop asyncio > server.log 2>&1"

echo [2/2] 等待 Server 就緒...
timeout /t 4 /nobreak > nul

echo 啟動 Agent...
echo.
python main.py

echo.
echo Agent 已結束。關閉此視窗即可。
pause
