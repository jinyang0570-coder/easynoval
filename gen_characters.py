#!/usr/bin/env python3
"""
One-shot characters.md generator for foundation phase.
Reads seed.txt + voice.md + world.md + CRAFT.md, calls writer model.
"""

import sys
from pathlib import Path

from api import call_writer, BASE_DIR


def main():
    seed_path = BASE_DIR / "seed.txt"
    world_path = BASE_DIR / "world.md"
    voice_path = BASE_DIR / "voice.md"
    craft_path = BASE_DIR / "CRAFT.md"

    if not seed_path.exists():
        print("ERROR: seed.txt not found. Run seed.py first.")
        sys.exit(1)

    seed = seed_path.read_text(encoding="utf-8")
    world = world_path.read_text(encoding="utf-8") if world_path.exists() else ""
    voice = voice_path.read_text(encoding="utf-8") if voice_path.exists() else ""
    craft = craft_path.read_text(encoding="utf-8") if craft_path.exists() else ""

    # Voice Part 2 only
    voice_part2 = voice
    if voice:
        voice_lines = voice.split('\n')
        for i, line in enumerate(voice_lines):
            if 'Part 2' in line:
                voice_part2 = '\n'.join(voice_lines[i:])
                break

    prompt = f"""为这部中文网文构建完整的角色设定集。这是 CHARACTERS.MD --
这个世界中所有角色的权威参考——他们的动机、说话方式、和隐藏的秘密。

种子创意：
{seed}

世界观（这些角色所处的世界）：
{world}

文风指引（小说的基调）：
{voice_part2}

角色创作要求：

### 三维度（Sanderson）
每个角色有三个独立维度（0-10）：
  主动性  讨喜度  能力
规则：至少两项高，或一项高且有明确成长弧光。

### 创伤/伤痛/谎言/渴望/需求框架
  过去创伤 -> 持续伤痛 -> 错误信念(谎言) -> 外在目标(由谎言驱动)
                                               -> 内在需求(与谎言对立)

### 对话区分度
1. 词汇水平 2. 句子长度 3. 正式程度
4. 口头禅 5. 问句比例 6. 打断模式
7. 比喻领域 8. 直接 vs 委婉

每个角色需包含：
- 姓名、年龄、定位
- 创伤/伤痛/渴望/需求/谎言链条（主要角色）
- 三维度数值及理由
- 弧光类型和发展轨迹
- 说话方式（含例句）
- 外貌（具体，不笼统）
- 小动作和无意识习惯
- 秘密
- 关键关系
- 主题作用

重要：
- 角色之间要相互关联。他们的欲望应该冲突。
- 每个秘密都应该是"如果暴露会改变故事"级别的。
- 全部用中文写作。
"""

    print("Calling writer model...", file=sys.stderr)
    result = call_writer(prompt, max_tokens=4000, temperature=0.7,
                         system="你是一位深谙中文网文角色设计的作家。你创造的角色有血有肉——"
                                 "有矛盾、有秘密、有你能听见的说话方式。全部用中文写作。")
    print(result)


if __name__ == "__main__":
    main()
