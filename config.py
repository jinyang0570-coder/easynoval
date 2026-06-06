"""
config.py — easynoval 全局配置

修改这里的值来定制输出行为，无需改动任何管线代码。
"""
from pathlib import Path

# ── 输出目录 ────────────────────────────────────────────────────────
# 所有最终生成的小说内容将被复制到这里，按小说名分文件夹存放。
# 默认为项目根目录下的 "output" 文件夹。
# 你可以改成任何绝对路径，例如：
#   OUTPUT_DIR = Path("D:/novels")
#   OUTPUT_DIR = Path("E:/我的小说")
OUTPUT_DIR = Path(__file__).parent / "output"

# ── 输出内容 ────────────────────────────────────────────────────────
# 是否在输出时包含以下文件：
COPY_WORLD = True       # 世界观 world.md
COPY_CHARACTERS = True  # 角色设定 characters.md
COPY_OUTLINE = True     # 大纲 outline.md
COPY_MANUSCRIPT = True  # 完整合集 manuscript.md
