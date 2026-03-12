@echo off
echo 啟動 MCP Server...
start cmd /k "cd /d C:\Users\USER\Downloads\code\mcp && C:\Users\USER\Downloads\code\venv\Scripts\python.exe server.py"

timeout /t 2 /nobreak > nul

echo 啟動 MCP Inspector...
start cmd /k "cd /d C:\Users\USER\Downloads\code\mcp && C:\Users\USER\Downloads\code\venv\Scripts\mcp.exe dev server.py"