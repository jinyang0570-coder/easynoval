#!/usr/bin/env python3
"""
EasyReader Desktop Launcher — 一键启动 Web 控制台
无需编译，双击即可运行。
"""
import os
import sys
import subprocess
import webbrowser
import time
import signal
from pathlib import Path

# 配置
PORT = 8000
SERVER_SCRIPT = Path(__file__).parent / "serve_novels.py"
DASHBOARD_URL = f"http://localhost:{PORT}/dashboard"

# 如果双击运行，用 pythonw 避免弹出控制台
if os.name == "nt" and sys.argv[0].endswith(".py"):
    # 确保用正确的 Python 解释器
    python = sys.executable or "python"


def main():
    server_proc = None

    try:
        # 确保在 easynoval 目录
        os.chdir(Path(__file__).parent)

        # 启动 serve_novels.py
        print(f"🚀 启动 EasyReader 服务器 (端口 {PORT})...")
        server_proc = subprocess.Popen(
            [sys.executable, str(SERVER_SCRIPT), str(PORT)],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )

        # 等待服务器启动
        print("⏳ 等待服务器就绪...")
        time.sleep(2)

        # 打开浏览器
        print(f"🌐 打开控制台: {DASHBOARD_URL}")
        webbrowser.open(DASHBOARD_URL)

        # 保持运行，显示日志
        print("📋 按 Ctrl+C 停止服务器\n")
        for line in server_proc.stdout:
            print(f"  {line}", end="")

    except KeyboardInterrupt:
        print("\n🛑 正在停止...")
    finally:
        if server_proc:
            server_proc.terminate()
            try:
                server_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server_proc.kill()
        print("✅ 服务器已停止")


if __name__ == "__main__":
    main()
