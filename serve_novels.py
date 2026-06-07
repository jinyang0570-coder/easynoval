"""
EasyReader WiFi 导入 — PC 端小说文件服务器
用法: python serve_novels.py [端口号]
默认端口 8000，在手机上打开 EasyReader → WiFi 导入 → 输入本机 IP:端口
"""

import sys
import json
import os
import socket
import urllib.parse
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

# 小说输出目录（根据你的项目结构调整）
NOVEL_DIRS = [
    Path(__file__).parent / "output" / "novels",  # easynoval 默认输出
    Path(__file__).parent / "novels",
    Path(__file__).parent / "seed.txt",
    Path("E:/my-novel"),                          # easynoval 生成的小说输出目录
]

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8000


class NovelAPIHandler(SimpleHTTPRequestHandler):
    """提供小说列表和下载的 HTTP 服务器"""

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/api/novels":
            self._list_novels()
        elif path.startswith("/download/"):
            self._download_file(path)
        else:
            # 返回简单的网页说明
            self._serve_help_page()

    def _list_novels(self):
        """JSON API: 列出所有可用的小说"""
        novels = []

        for entry in NOVEL_DIRS:
            if not entry.exists():
                continue

            if entry.is_file() and entry.suffix == ".txt":
                # 单个 .txt 文件（如 seed.txt）
                novels.append(self._make_novel_info(
                    name=entry.stem,
                    novel_dir=entry.parent,
                    source_dir=entry.parent,
                    is_fulltext=True,
                ))
                continue

            if not entry.is_dir():
                continue

            # 如果是 novel 仓库目录（包含小说子目录）
            for sub in sorted(entry.iterdir()):
                if not sub.is_dir():
                    if sub.suffix == ".txt":
                        # 仓库根目录下的 .txt 文件
                        novels.append(self._make_novel_info(
                            name=sub.stem,
                            novel_dir=entry,
                            source_dir=entry,
                            is_fulltext=True,
                        ))
                    continue

                # 检查子目录是否是小说（包含 txt/ 或 chapters/）
                txt_dir = sub / "txt"
                chapters_dir = sub / "chapters"
                has_txt = txt_dir.is_dir() and any(f.suffix == ".txt" for f in txt_dir.iterdir())
                has_chapters = chapters_dir.is_dir() and any(f.suffix in (".txt", ".md") for f in chapters_dir.iterdir())

                if has_txt or has_chapters:
                    source_dir = txt_dir if has_txt else chapters_dir
                    novels.append(self._make_novel_info(
                        name=sub.name,
                        novel_dir=sub,
                        source_dir=source_dir,
                        is_fulltext=False,
                    ))

        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(novels, ensure_ascii=False, indent=2).encode("utf-8"))

    def _make_novel_info(self, name, novel_dir, source_dir, is_fulltext):
        """构造小说信息字典"""
        # 读取简介：从 seed.txt（中文简介）或 outline.md
        description = ""
        # 优先从 easynoval 项目的 seed.txt 读取中文简介
        seed_candidates = [
            novel_dir / ".." / ".." / "seed.txt",  # E:/my-novel/../easynoval/seed.txt → 不对
            Path(__file__).parent / "seed.txt",       # E:/study/easynoval/seed.txt
            novel_dir / "seed.txt",
        ]
        if is_fulltext:
            seed_candidates.insert(0, source_dir / f"{name}.txt")
        for desc_file in seed_candidates:
            desc_file = desc_file.resolve()
            if desc_file.exists():
                text = desc_file.read_text(encoding="utf-8", errors="ignore").strip()
                lines = text.split("\n")
                desc_lines = [l for l in lines if l.strip() and not l.startswith("#") and not l.startswith("=")]
                description = "\n".join(desc_lines[:5])[:500]
                if description:
                    break

        if is_fulltext:
            # 单个 txt 文件模式
            target = source_dir / f"{name}.txt"
            if not target.exists():
                # 尝试找全集.txt
                candidates = list(source_dir.glob("*.txt"))
                target = candidates[0] if candidates else None
            size = target.stat().st_size if target and target.exists() else 0
            return {
                "name": name,
                "description": description,
                "chapterCount": 1,
                "size": size,
                "type": "fulltext",
                "filename": target.name if target else f"{name}.txt",
            }
        else:
            # 分章模式：统计 .txt 文件数
            txt_files = sorted(source_dir.glob("*.txt"))
            total_size = sum(f.stat().st_size for f in txt_files)

            # 从第一章内容提取简介（如果没有 seed.txt）
            if not description and txt_files:
                first_ch = txt_files[0].read_text(encoding="utf-8", errors="ignore").strip()
                desc_lines = [l for l in first_ch.split("\n")[:8] if l.strip() and not l.startswith("#")]
                description = "\n".join(desc_lines[:3])[:300]

            # 计算相对路径用于下载 — 指向 txt/ 子目录
            # source_dir 可能是 E:/my-novel/规则怪谈：地铁12号线/txt
            # filename 应为 规则怪谈：地铁12号线/txt（相对于 novel 仓库根目录）
            rel_to = source_dir.parent.parent  # E:/my-novel/
            try:
                rel_path = str(source_dir.relative_to(rel_to)).replace("\\", "/")
            except ValueError:
                rel_path = source_dir.name

            return {
                "name": name,
                "description": description,
                "chapterCount": len(txt_files),
                "size": total_size,
                "type": "folder",
                "filename": rel_path,
            }

    def _download_file(self, path):
        """下载小说文件（ZIP 压缩文件夹 或 单个 txt）"""
        filepath = urllib.parse.unquote(path.lstrip("/download/"))
        # 安全检查：禁止路径穿越
        if ".." in filepath or filepath.startswith("/"):
            self.send_error(403, "Forbidden")
            return

        # 查找文件 — 遍历所有可能的基础路径
        search_bases = []
        for entry in NOVEL_DIRS:
            if not entry.exists():
                continue
            if entry.is_dir():
                search_bases.append(entry)
                # 也搜索子目录（小说目录本身）
                for sub in entry.iterdir():
                    if sub.is_dir():
                        for txt_sub in [sub / "txt", sub / "chapters"]:
                            if txt_sub.is_dir():
                                search_bases.append(txt_sub)
            else:
                search_bases.append(entry.parent)

        for base in search_bases:
            target = base / filepath
            if target.exists():
                if target.is_dir():
                    # 打包文件夹为 ZIP（递归搜索子目录中的 .txt 文件）
                    import io
                    import zipfile
                    buf = io.BytesIO()
                    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                        for tf in sorted(target.rglob("*.txt")):
                            # 相对于 target 的路径
                            arcname = str(tf.relative_to(target))
                            zf.write(tf, arcname)
                    buf.seek(0)
                    self.send_response(200)
                    self.send_header("Content-Type", "application/zip")
                    self.send_header("Content-Disposition", f'attachment; filename="{target.name}.zip"')
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    self.wfile.write(buf.getvalue())
                    return
                else:
                    # 单个文件
                    self.send_response(200)
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Content-Disposition", f'attachment; filename="{target.name}"')
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    with open(target, "rb") as f:
                        self.wfile.write(f.read())
                    return

        # 如果没找到，尝试找 txt/ 子目录
        for base in search_bases:
            txt_sub = base / "txt"
            if txt_sub.is_dir():
                target = txt_sub / filepath
                if target.exists():
                    self.send_response(200)
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Content-Disposition", f'attachment; filename="{target.name}"')
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    with open(target, "rb") as f:
                        self.wfile.write(f.read())
                    return

        self.send_error(404, "Not Found")

    def _serve_help_page(self):
        """返回使用说明页面"""
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="utf-8"><title>EasyReader WiFi 导入</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body {{ font-family: sans-serif; max-width: 600px; margin: 40px auto; padding: 0 16px; }}
code {{ background: #f0f0f0; padding: 2px 6px; border-radius: 3px; }}
</style>
</head>
<body>
<h2>📖 EasyReader 小说服务器</h2>
<p>服务器运行中 ✅</p>
<p>在手机上打开 EasyReader → <strong>WiFi 导入</strong> → 输入以下地址：</p>
<p><code>http://{self._get_local_ip()}:{PORT}</code></p>
<hr>
<p>API 接口：</p>
<ul>
<li><a href="/api/novels">/api/novels</a> — 查看小说列表</li>
</ul>
</body>
</html>"""
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def _get_local_ip(self):
        """获取本机局域网 IP"""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"

    def log_message(self, format, *args):
        """精简日志输出"""
        try:
            if len(args) >= 3:
                sys.stderr.write(f"[EasyReader] {args[0]} {args[1]} {args[2]}\n")
            elif len(args) >= 1:
                sys.stderr.write(f"[EasyReader] {args[0]}\n")
        except Exception:
            pass


if __name__ == "__main__":
    ip = "0.0.0.0"
    print(f"""
╔══════════════════════════════════════════╗
║      EasyReader WiFi 导入服务器          ║
║──────────────────────────────────────────║
║  服务器地址: http://{NovelAPIHandler.do_GET.__get__(None, NovelAPIHandler)._get_local_ip() if False else socket.gethostbyname(socket.gethostname())}:{PORT}  ║
║  手机导入: 打开 EasyReader → WiFi 导入    ║
╚══════════════════════════════════════════╝
    """)
    server = HTTPServer((ip, PORT), NovelAPIHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务器已停止")
        server.server_close()
