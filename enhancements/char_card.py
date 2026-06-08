"""
char_card.py — 角色卡引擎

功能:
  为每个主要角色建独立人设卡，写对话时按角色人设生成回应，
  解决 AI 写作中"所有角色说话方式雷同"的核心问题。

参考来源: NovelCrafter 角色卡系统
  - 角色卡字段设计: 性格维度、知识状态、关系网络、语音特征
  - 对话一致性机制: 写章节时查询角色卡，确保角色"记住"自己知道什么

设计思路:
  1. gen_characters.py 完成后，角色卡引擎从 characters.md 解析每个角色
  2. 为每个角色生成结构化角色卡 (JSON)，存入 char_cards/ 目录
  3. draft_chapter.py 写对话场景时，调用本模块查询参与角色的角色卡
  4. 角色卡会随剧情推进更新（知识状态、关系变化）

角色卡字段设计（参考 NovelCrafter）:
  {
    "name": "角色名",
    "archetype": "定位（主角/配角/反派等）",
    "personality": {
      "traits": ["勇敢", "多疑", ...],      // 性格特质
      "dimensions": {                        // 三维度（Sanderson）
        "主动性": 8, "讨喜度": 5, "能力": 7
      }
    },
    "speech": {
      "vocab_level": "通俗/文雅/粗犷",       // 词汇水平
      "sentence_length": "短促/中等/冗长",    // 句子长度
      "formality": "正式/随意",              // 正式程度
      "catchphrase": "...",                  // 口头禅
      "interruption_pattern": "高/中/低",    // 打断模式
      "metaphor_domain": "武道/医术/市井",   // 比喻领域
      "directness": "直接/委婉/迂回",        // 表达方式
      "example_lines": ["例句1", "例句2"]     // 典型对话样本
    },
    "knowledge": {
      "known_facts": ["知道主角的真实身份"],   // 截止当前章节知道的信息
      "unknown_facts": ["不知道反派的阴谋"],   // 不知道的信息
    },
    "relationships": {
      "角色B": {"status": "信任/怀疑/敌对", "level": 8},
      "角色C": {"status": "暗恋", "level": 6},
    },
    "current_state": {
      "emotion": "愤怒/焦虑/平静",
      "short_term_goal": "找到证据",
      "chapter_last_seen": 12
    },
    "arc": "成长弧光描述"
  }

管线集成点:
  - foundation 阶段后: 从 characters.md 批量生成角色卡
  - draft_chapter.py 中: 对话场景前查询参与角色
  - 每章写完后: 更新角色知识状态和关系变化
"""

import json
import re
from pathlib import Path

from api import BASE_DIR, call_writer

CHAR_CARDS_DIR = BASE_DIR / "char_cards"


# ── 初始化 ──────────────────────────────────────────────────────────

def ensure_dir():
    CHAR_CARDS_DIR.mkdir(exist_ok=True)


def card_path(name: str) -> Path:
    return CHAR_CARDS_DIR / f"{name}.json"


# ── 核心 API ────────────────────────────────────────────────────────

def generate_cards() -> list[dict]:
    """
    从 characters.md 解析所有角色，生成角色卡。
    在 foundation 阶段完成后调用。

    参考 NovelCrafter:
      - 角色卡需要包含"说话方式样本"供模型参考
      - 每个角色的对话风格应有 3-5 句例句

    Returns:
        list[dict]: 生成的角色卡列表
    """
    raise NotImplementedError("TODO: 实现角色卡生成")


def get_card(name: str) -> dict | None:
    """
    获取指定角色的角色卡。

    Args:
        name: 角色名

    Returns:
        dict | None: 角色卡数据，不存在则返回 None
    """
    path = card_path(name)
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def enrich_dialogue(chapter_num: int, scene_context: str,
                    participants: list[str]) -> str:
    """
    核心功能: 为对话场景注入角色人设。

    在 draft_chapter.py 写章节前调用，返回角色对话指导文本，
    附加到 prompt 中。

    Args:
        chapter_num: 当前章节号
        scene_context: 当前场景描述
        participants: 参与对话的角色名列表

    Returns:
        str: 要追加到 prompt 的对话指导文本

    实现思路（参考 NovelCrafter）:
      1. 加载所有参与角色的角色卡
      2. 提取每个人的说话方式和当前状态
      3. 生成对话指导文本，强调:
         - 每个人的说话风格差异
         - 当前各自知道什么/不知道什么
         - 当前彼此的关系状态
    """
    raise NotImplementedError("TODO: 实现对话增强")


def update_knowledge(chapter_num: int, events: list[str]):
    """
    每章完成后更新角色知识状态。
    跟踪角色"知道什么"和"不知道什么"，确保信息不对称。

    参考 NovelCrafter 的"知识状态"机制:
      - 主角知道的事，配角不一定知道
      - 信息差是制造悬念的核心工具

    Args:
        chapter_num: 当前章节号
        events: 本章发生的关键事件列表
    """
    raise NotImplementedError("TODO: 实现知识状态更新")
