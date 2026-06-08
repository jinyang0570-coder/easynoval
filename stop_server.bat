@echo off
title 停止 EasyReader 服务器
echo 正在停止 EasyReader 服务器...
taskkill /f /im python.exe 2>nul
taskkill /f /im pythonw.exe 2>nul
echo 服务器已停止。
pause
