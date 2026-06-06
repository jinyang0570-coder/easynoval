@echo off
echo === 终止后台下载 ===
taskkill /f /im curl.exe 2>nul
taskkill /f /im curl 2>nul
echo 已清理

echo === 设置 Git 路径 ===
set PATH=C:\Program Files\Git\bin;C:\Program Files\Git\cmd;%PATH%

echo === 初始化 Git 仓库 ===
cd /d E:\study\easynoval
git init
git add -A
git commit -m "Initial commit: easynoval novel writing pipeline"
git branch -M main

echo === 添加远程仓库 ===
git remote add origin https://github.com/jinyang0570-coder/easynoval.git

echo === 推送到 GitHub ===
git push -u origin main

echo === 完成！===
echo 访问: https://github.com/jinyang0570-coder/easynoval
pause
