#!/usr/bin/env python3
"""
seed.py — 生成小说种子概念，并自动存入种子库。

用法:
  uv run python seed.py                    # 生成 10 个概念
  uv run python seed.py --count=5          # 生成 5 个概念
  uv run python seed.py --riff "我的想法"   # 基于已有想法发散
  uv run python seed.py --list             # 列出种子库中的种子
  uv run python seed.py --view 3           # 查看种子库中第 3 个种子详情
"""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from api import call_writer, check_api_key, BASE_DIR

# ── 种子库 ──────────────────────────────────────────────────────────
SEED_STASH_DIR = Path("E:/my-novel/_seed_stash")
SEED_INDEX = SEED_STASH_DIR / "index.json"


def ensure_stash():
    SEED_STASH_DIR.mkdir(parents=True, exist_ok=True)
    if not SEED_INDEX.exists():
        SEED_INDEX.write_text("[]", encoding="utf-8")


def load_index() -> list[dict]:
    ensure_stash()
    return json.loads(SEED_INDEX.read_text(encoding="utf-8"))


def save_index(index: list[dict]):
    SEED_INDEX.write_text(
        json.dumps(index, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def extract_title(content: str) -> str:
    """从种子文本中提取标题（第一行含"序号. 标题"的行）。"""
    for line in content.strip().split("\n"):
        line = line.strip()
        # 匹配 "1. 标题"、"## 1.【都市脑洞】《书名》" 或 "1. 书名"
        m = re.match(r"^#*\s*\d+[\.\、]\s*(?:【[^】]*】)?《?(.+?)》?\s*$", line)
        if m:
            return m.group(1).strip()
        # 也匹配 "1. 标题" 不带书名号
        m = re.match(r"^#*\s*\d+[\.\、]\s*(.+?)$", line)
        if m:
            return m.group(1).strip()
    # 回退：取前 40 字
    return content.strip()[:40]


def is_duplicate(title: str, index: list[dict]) -> bool:
    """基于标题去重（忽略大小写和标点）。"""
    norm = re.sub(r"[^\w\u4e00-\u9fff]", "", title).lower()
    for entry in index:
        existing = re.sub(r"[^\w\u4e00-\u9fff]", "", entry.get("title", "")).lower()
        if norm == existing:
            return True
        # 如果标题相似度极高也算重复
        if len(norm) > 5 and (norm in existing or existing in norm):
            return True
    return False


def save_seeds_to_stash(full_text: str, index: list[dict]) -> list[dict]:
    """将生成的种子解析并存入种子库，返回新增的条目。"""
    # 按 "N. TITLE" 或 "## N.【风格】《书名》" 分割概念
    blocks = re.split(r"\n(?=#*\s*\d+[\.\、])", full_text)
    new_entries = []
    for block in blocks:
        block = block.strip()
        if not block or len(block) < 50:
            continue
        title = extract_title(block)
        if not title:
            continue
        if is_duplicate(title, index):
            continue
        entry = {
            "id": len(index) + len(new_entries) + 1,
            "title": title,
            "content": block,
            "created_at": datetime.now().isoformat(),
            "used": False,
        }
        new_entries.append(entry)
    if new_entries:
        index.extend(new_entries)
        save_index(index)
    return new_entries


def list_seeds(index: list[dict]):
    """打印种子库列表。"""
    if not index:
        print("📭 种子库为空，还没有保存的种子。")
        return
    print(f"\n📚 种子库共 {len(index)} 个种子：")
    print("=" * 60)
    for i, entry in enumerate(index, 1):
        used = "✅ 已用" if entry.get("used") else "⏳ 未用"
        created = entry.get("created_at", "")[:10]
        print(f"  {i:3d}. {entry['title'][:50]}")
        print(f"       {used}  |  {created}")
    print("=" * 60)


def view_seed(index: list[dict], num: int):
    """查看种子库中某个种子的完整内容。"""
    if not index:
        print("📭 种子库为空。")
        return
    if num < 1 or num > len(index):
        print(f"❌ 编号 {num} 超出范围（1-{len(index)}）")
        return
    entry = index[num - 1]
    print(f"\n{'=' * 60}")
    print(f"  #{entry['id']}  {entry['title']}")
    print(f"  创建: {entry['created_at'][:19]}")
    print(f"  状态: {'✅ 已用于创作' if entry.get('used') else '⏳ 未使用'}")
    print(f"{'=' * 60}")
    print(entry["content"])
    print(f"{'=' * 60}")


GENERATE_PROMPT = """生成 {count} 个纯正的中文网文种子概念。每个都要是一个
可以从中构建完整小说的完整前提设定。

每个概念需提供以下内容：

序号. 书名（暂定名，要抓人、有网文味）
钩子：一句话就能让读者想点进来看。要具体、有冲突、有悬念。
核心爽点：这本书最大的爽点是什么？——降维打击？高智商博弈？
  知识碾压？极致反差？情绪宣泄？苟道爆发？躺平变强？
金手指/核心设定：主角凭什么与众不同？系统/能力/知识/重生/身份？
  设定了什么有趣的规则或限制？
核心冲突：主角面对的最大困境是什么？敌人、规则、还是自己的内心？
为什么能火：一句话说明这个设定为什么能吸引读者持续追读。

在 {count} 个概念中覆盖以下热门方向（每个方向至少出一个）：

【都市大类——全平台流量第一】
  1. 都市脑洞/反套路异能——反传统系统，冷门职业异能、被动变强、
     因果金手指，单女主/无CP搞事业
  2. 赘婿/战神/神医逆袭——开局受辱、身份反差、隐世大佬、高频打脸，
     融合神医/古武/隐世家族设定
  3. 现实重生/年代种田——重生七八十年代，靠手艺/经商/种地/实业致富，
     乡村振兴、返乡创业，写实向小人物成长
  4. 都市高武/灵气复苏——现代灵气复苏，觉醒武道异能，全民修炼
  5. 硬核国术/纯武道——无系统、无真气、纯肉身武道，拳拳到肉筋骨发力，
     参考《龙蛇演义》国术流：明劲→暗劲→化劲→抱丹→打破虚空

【玄幻/仙侠——付费订阅基本盘】
  5. 轻松躺平修仙——反内卷修仙，主角躺平摆烂，挂机自动变强，
     道侣/徒弟修炼自己涨修为，轻松搞笑
  6. 传统凡人流修仙——凡人起步、步步苦修、资源稀缺、写实修仙
  7. 洪荒/太古无敌流——开局巅峰、扮猪吃虎、横扫诸天
  8. 古典仙侠精品——文风厚重、侠义群像、权谋修仙
  ※ 参考雾外江山风格：强设定+大世界观，把创新系统（卡牌/道棋/金章等）
    融入传统仙侠骨架，修炼体系严谨、主角杀伐果断、节奏稳爽

【无限流+规则怪谈——增速黑马，短剧改编之王】
  9. 规则怪谈——中式民俗+诡异副本，破解诡异规则求生，单元剧反转
  10. 传统无限闯关——穿梭影视/游戏/灵异副本，智斗闯关

【历史架空——万订率极高】
  11. 唐宋明穿越基建——种田基建、改良农具、朝堂权谋、硬核考据
  12. 明末乱世争霸——乱世起兵、练兵割据、军政协商
  13. 历史脑洞重生——重生古代小人物，现代知识改变历史

【灵异民俗/中式悬疑——2025崛起新热门】
  14. 中式民俗怪谈——捞尸/出马/风水，本土克苏鲁，民间传说乡土诡事

【科幻/末世——稳步回暖】
  15. 星际基建/机甲科幻——星际殖民、文明发展、宇宙争霸
  16. 末世求生——天灾末世、囤货基建、废土生存、写实生存风
  17. 克苏鲁西幻/诡秘体系——序列超凡、蒸汽朋克世界观

【其他热门/潜力赛道】
  18. 二次元同人——火影/海贼/斗罗等热门IP，苟道发育/幕后黑手流
  19. 反套路/发疯文学——主角癫狂不按常理出牌，解构套路，情绪宣泄
  20. 军事谍战/体育竞技/异界种田等小众潜力方向

每个概念要锚定在一个明确的风格方向上，风格要纯、不要混搭。
不要把一个都市脑洞的设定强行塞进仙侠世界里。

不要生成：
  - 天选之子类预言
  - 黑暗魔王 / 终极邪恶作为主要反派
  - 西方奇幻背景（精灵、矮人、骑士、魔法学院等）
  - 三角恋作为核心剧情
  - 东西方元素生硬混合的"大杂烩"
"""

RIFF_PROMPT = """我有一个小说种子的想法：

"{idea}"

基于这个概念生成 5 个变体。保留原核心创意的有趣之处，
但朝不同的网文风格方向推进。每个变体需提供：

序号. 书名
钩子：一句话。
风格方向：这个变体走什么风格？（都市高武/规则怪谈/历史权谋/
  反套路/仙侠创新/系统职业/苟道/重生复仇/无限流/末世基建）
不同之处：你改变了原始创意的什么部分，为什么？
核心爽点：最大的爽点是什么？
金手指/核心设定：主角凭什么？
核心冲突：困境是什么？

让变体之间真正地不同——不要只改表面细节。
改变风格方向、主角定位、核心冲突、爽点类型。
每个变体的风格要纯粹，不要混搭。
"""


def main():
    parser = argparse.ArgumentParser(description="生成小说种子概念并存入种子库")
    parser.add_argument("--count", type=int, default=10,
                        help="生成概念数量（默认: 10）")
    parser.add_argument("--riff", type=str, default=None,
                        help="基于已有想法发散")
    parser.add_argument("--list", action="store_true",
                        help="列出种子库中的种子")
    parser.add_argument("--view", type=int, default=None,
                        help="查看种子库中指定编号的种子详情")
    args = parser.parse_args()

    # ── 种子库操作 ──────────────────────────────────────────────────
    ensure_stash()
    index = load_index()

    if args.list:
        list_seeds(index)
        return

    if args.view is not None:
        view_seed(index, args.view)
        return

    # ── 生成种子概念 ────────────────────────────────────────────────
    check_api_key()

    if args.riff:
        print(f"基于想法发散: {args.riff}\n")
        prompt = RIFF_PROMPT.format(idea=args.riff)
    else:
        print(f"正在生成 {args.count} 个种子概念...\n")
        prompt = GENERATE_PROMPT.format(count=args.count)

    result = call_writer(prompt, max_tokens=8000, temperature=1.0,
                         system="你是一位深谙2026年中文网文市场的资深编辑/作家。"
                                 "你对都市脑洞、赘婿逆袭、年代重生、都市高武、"
                                 "硬核国术、躺平修仙、凡人流、规则怪谈、历史基建、"
                                 "中式民俗、末世求生、星际科幻、二次元同人等"
                                 "全赛道主流风格了如指掌。"
                                 "你深入研究过雾外江山（《太乙》《大道独行》"
                                 "《元始金章》）、梦入神机（《龙蛇演义》国术流）"
                                 "等大神的创作风格。"
                                 "你擅长在热门赛道中找出独特的切入点，"
                                 "每个概念都风格纯粹、爽点明确、有市场潜力。"
                                 "全部用中文输出。")

    print(result)

    # ── 自动存入种子库 ──────────────────────────────────────────────
    new_entries = save_seeds_to_stash(result, index)
    if new_entries:
        print(f"\n📦 已将 {len(new_entries)} 个新种子存入种子库 → {SEED_STASH_DIR}")
    else:
        print("\n📦 所有种子已在库中，无新增（已去重）。")

    print("\n" + "=" * 60)
    print("下一步：")
    print("  用 seed.py --list 查看种子库")
    print("  用 seed.py --view N 查看种子详情")
    print("  选中的种子会被写入 seed.txt，然后执行管线。")


if __name__ == "__main__":
    main()
