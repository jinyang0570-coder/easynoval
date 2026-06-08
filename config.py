"""
config.py — easynoval 全局配置

修改这里的值来定制输出行为，无需改动任何管线代码。
"""
from pathlib import Path

# ── 输出目录 ────────────────────────────────────────────────────────
# 原始数据目录（管线产出：chapters/, seed.txt, outline.md 等）
OUTPUT_DIR = Path("E:/my-novel")

# 纯文本阅读格式目录（make_reader.py 生成的 txt 存放于此）
# 结构: <OUTPUT_DIR>/_txt/<书名>/ch_XX.txt
TXT_DIR = OUTPUT_DIR / "_txt"

# 有声书目录（gen_audiobook.py 生成的 MP3 存放于此）
# 结构: <OUTPUT_DIR>/_audiobook/<书名>/ch_XX.mp3
AUDIOBOOK_DIR = OUTPUT_DIR / "_audiobook"

# ── 输出格式 ────────────────────────────────────────────────────────
# 支持多种输出格式，用逗号分隔，可同时启用多种：
#   "md"      — Markdown 格式（默认，保留标题标记）
#   "txt"     — 纯文本格式（去掉 Markdown 标记，适合手机阅读APP）
#   "html"    — 生成小说阅读网站（带目录导航，适合电脑浏览器）
#   "audiobook" — 用 edge-tts 生成有声书 MP3
OUTPUT_FORMATS = ["md", "txt", "html", "audiobook"]

# ── 输出内容 ────────────────────────────────────────────────────────
COPY_WORLD = True       # 世界观 world.md
COPY_CHARACTERS = True  # 角色设定 characters.md
COPY_OUTLINE = True     # 大纲 outline.md
COPY_MANUSCRIPT = True  # 完整合集 manuscript.md

# ── 小说规模配置 ────────────────────────────────────────────────────
# 预设模板（key=模板名，value=目标总字数/目标章数/每章字数）
# 设 None 的项由系统自动计算：总字数 ≈ 章数 × 每章字数
NOVEL_SCALE_PRESETS = {
    "短篇":   {"总字数":   50000,   "章数":  10, "每章字数":  5000},
    "中篇":   {"总字数":  150000,   "章数":  30, "每章字数":  5000},
    "长篇":   {"总字数":  500000,   "章数": 100, "每章字数":  5000},
    "超长篇": {"总字数": 3000000,   "章数": 500, "每章字数":  6000},
}

# 当前选中的模板名。设为 None 则启用下面的自定义参数
NOVEL_SCALE = "长篇"

# ── 自定义参数（NOVEL_SCALE = None 时生效）────────────────────────
# 三个参数中只需要设两个，第三个自动算出
CUSTOM_TOTAL_WORDS = None      # 目标总字数（如 500000 = 50 万字）
CUSTOM_CHAPTERS = None         # 目标章数（如 100 章）
CUSTOM_WORDS_PER_CHAPTER = None  # 每章目标字数（如 5000 字）

# ── 增强模块（可插拔，默认全关）───────────────────────────────────
# 设为 True 启用对应模块。可单选可多选，未来可追加新模块。
# 每个模块独立运行，不修改管线现有逻辑，只在关键节点"插入"。
ENHANCEMENTS = {
    # 写作时→对话：角色卡引擎，让每个角色的对话符合人设
    "char_card": False,
    # 写作间→支线：幕间推演，让角色自主互动生成支线素材
    "interact_sim": False,
    # 评审时→纠偏：角色一致性检查，检测OOC行为
    "char_check": False,
    # 规划时→节奏：节奏优化，紧张章节后自动插入透气章
    "pacing_optimizer": False,
    # 写完后→润色：对话润色，加口语感/打断/小动作/潜台词
    "dialogue_polish": False,
    # 写作时+评审：反AI套话过滤，禁用/限用高频AI表达
    "anti_ai_filter": False,
    # 写作时→趣味：趣味支线注入，配角拌嘴/路人吐槽/内心弹幕
    "flavor_inject": False,
    # 写作时→沉浸：世界观自然渗透，感官细节嵌入场景描写
    "world_detail_inject": False,
}
