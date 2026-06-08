@echo off
title EasyReader 控制台
echo ========================================
echo   EasyReader 控制台 — 启动中...
echo ========================================
echo.
cd /d "%~dp0"
start "" /B pythonw launcher.py 2>nul
echo 服务器已启动！
echo 浏览器正在打开控制台...
echo.
echo 如果浏览器没有自动打开，请访问：
echo   http://localhost:8000/dashboard
echo.
echo 关闭此窗口不会停止服务器。
echo 要停止服务器，请运行: stop_server.bat
echo.
pause
