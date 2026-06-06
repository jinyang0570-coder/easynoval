#!/usr/bin/env python3
"""
Generate canon.md by extracting all hard facts from world.md + characters.md.
"""

import sys
from pathlib import Path

from api import call_writer, BASE_DIR


def main():
    for f in ["seed.txt", "world.md", "characters.md"]:
        if not (BASE_DIR / f).exists():
            print(f"ERROR: {f} not found")
            sys.exit(1)

    seed = (BASE_DIR / "seed.txt").read_text(encoding="utf-8")
    world = (BASE_DIR / "world.md").read_text(encoding="utf-8")
    characters = (BASE_DIR / "characters.md").read_text(encoding="utf-8")

    prompt = f"""从以下规划文档中提取所有硬事实，构建结构化的设定数据库。
"硬事实"是作者绝不能矛盾的内容：名称、年龄、日期、外貌描述、
超自然系统规则、地理、关系、已确立的事件。

来源文档：

=== SEED.TXT ===
{seed}

=== WORLD.MD ===
{world}

=== CHARACTERS.MD ===
{characters}

输出格式（全部用中文）：

## 地理
## 时间线
## 超自然系统规则
## 角色事实
## 政治/势力
## 文化
## 故事内已确立事件

规则：
- 每条事实一个要点。简短。具体。可核查。
- 在每条事实后标注来源（world.md 或 characters.md）。
- 目标至少 80-120 条。尽量详尽。
- 如果两个文档给出略有不同的细节，标注差异。
- 不要发明事实。只记录明确陈述的内容。
"""

    print("Calling writer model...", file=sys.stderr)
    result = call_writer(prompt, max_tokens=4000, temperature=0.2,
                         system="你是一位严谨的中文网文设定编辑。你精确、详尽地从规划文档中提取硬事实。"
                                 "绝不发明源材料中没有的事实。每条记录都必须可追溯到来源文档中的具体陈述。")
    print(result)


if __name__ == "__main__":
    main()
