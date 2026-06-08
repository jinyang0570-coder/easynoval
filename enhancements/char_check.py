"""
char_check.py — 角色一致性检查

功能:
  在评审阶段，逐章验证每个角色的行为是否符合其人设设定。
  检测到 OOC（Out of Character）行为时，标记为修改项。

参考来源: NovelCrafter + Generative Agents
  - NovelCrafter: 角色卡的一致性维护机制
  - Generative Agents: 用角色记忆来判断行为是否"合理"

设计思路:
  1. 读取角色的角色卡（人设设定）
  2. 读取章节文本
  3. 针对每个角色的对话和行为，判断是否偏离人设
  4. 偏离程度评分：轻微 / 中等 / 严重
  5. 产出 OOC 报告，供修改阶段参考

检查维度:
  - 对话风格: 角色是否说了不符合其说话方式的话
  - 知识状态: 角色是否知道了他不该知道的信息
  - 行为模式: 角色是否做了不符合其性格的事
  - 关系状态: 角色之间的互动是否符合当前关系

管线集成点:
  - evaluate.py 的评审阶段
  - 可作为 reader_panel.py 的补充检查
"""

from pathlib import Path

from api import BASE_DIR, call_judge


def check_chapter(chapter_text: str, chapter_num: int,
                  character_cards: list[dict]) -> list[dict]:
    """
    检查单章中所有角色的行为一致性。

    Args:
        chapter_text: 章节文本
        chapter_num: 章节号
        character_cards: 所有角色的角色卡列表

    Returns:
        list[dict]: OOC 问题列表
          [
            {
              "character": "角色名",
              "chapter": N,
              "severity": "轻微/中等/严重",
              "issue": "具体问题描述",
              "quote": "出问题的原文引用",
              "expected": "按人设应该怎样"
            }
          ]
    """
    raise NotImplementedError("TODO: 实现角色一致性检查")


def check_full_novel(character_cards: list[dict]) -> list[dict]:
    """
    检查整部小说的角色一致性。

    适用于管线评审阶段，生成全书的 OOC 报告。

    Args:
        character_cards: 所有角色的角色卡列表

    Returns:
        list[dict]: 全书 OOC 问题汇总
    """
    raise NotImplementedError("TODO: 实现全本一致性检查")


def check_knowledge_consistency(chapter_num: int, chapter_text: str,
                                card: dict) -> list[str]:
    """
    检查单个角色的"知识状态"一致性。

    核心逻辑:
      - 角色不应该知道尚未透露给 TA 的信息
      - 角色应该记得 TA 亲身经历过的事
      - 信息不对称是悬疑的基础，但必须合理

    Args:
        chapter_num: 当前章节号
        chapter_text: 章节文本
        card: 该角色的角色卡

    Returns:
        list[str]: 知识状态不一致的问题描述列表
    """
    raise NotImplementedError("TODO: 实现知识状态一致性检查")
