"""
config.py — easynoval 全局配置

修改这里的值来定制输出行为，无需改动任何管线代码。
"""
from pathlib import Path

# ── 输出目录 ────────────────────────────────────────────────────────
# 所有最终生成的小说内容将被复制到这里，按小说名分文件夹存放。
OUTPUT_DIR = Path("E:/my-novel")

# ── 输出格式 ────────────────────────────────────────────────────────
# 支持多种输出格式，用逗号分隔，可同时启用多种：
#   "md"      — Markdown 格式（默认，保留标题标记）
#   "txt"     — 纯文本格式（去掉 Markdown 标记，适合手机阅读APP）
#   "html"    — 生成小说阅读网站（带目录导航，适合电脑浏览器）
OUTPUT_FORMATS = ["md", "txt", "html"]

# ── 输出内容 ────────────────────────────────────────────────────────
COPY_WORLD = True       # 世界观 world.md
COPY_CHARACTERS = True  # 角色设定 characters.md
COPY_OUTLINE = True     # 大纲 outline.md
COPY_MANUSCRIPT = True  # 完整合集 manuscript.md
