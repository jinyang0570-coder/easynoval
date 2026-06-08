"""
world_detail_inject.py — 世界观自然渗透

功能:
  在写作时，从 world.md 中提取 3-5 个感官细节，
  自然嵌入场景描写中，取代大段说明式世界观展示。
  让世界观"渗出来"而不是"倒出来"。

参考来源: 网文写作"Show, Don't Tell"原则
  - 好的世界观展示: 主角踩在青墨石路面上+脚尖传来微凉触感
    坏的展示: "这个城市使用一种叫青墨石的建筑材料"
  - 细节的选择要服务于当前场景的氛围和角色情绪

设计思路:
  1. 从 world.md 中提取"可嵌入"的感官细节库
  2. 按类别分类（视觉/听觉/嗅觉/触觉/味觉）
  3. 按当前场景匹配最合适的细节
  4. 自然嵌入描写中，不打断叙事流
  5. 避免重复使用同一个细节

细节分类:
  - 视觉: 建筑风格、服饰特点、光线色彩、自然景观
  - 听觉: 环境音、市井声、语音特点、音乐
  - 嗅觉: 气味（食物/植物/环境/人物）
  - 触觉: 材质（衣物/路面/器物）、温度、湿度
  - 味觉: 食物饮品、空气中的味道

管线集成点:
  - draft_chapter.py 写场景描写时
  - 在 prompt 中追加可用的世界观细节建议
"""

import json
import random
from pathlib import Path

from api import BASE_DIR


# ── 细节库管理 ──────────────────────────────────────────────────────

DETAILS_CACHE = None  # 懒加载缓存


def load_details() -> dict:
    """
    从 world.md 中提取可嵌入的感官细节库。

    解析 world.md，提取每个设定点的"可展示"细节。
    结果按五感分类缓存。

    Returns:
        dict: {
          "visual": ["...", "..."],
          "auditory": ["...", "..."],
          "olfactory": ["...", "..."],
          "tactile": ["...", "..."],
          "gustatory": ["...", "..."]
        }
    """
    global DETAILS_CACHE
    raise NotImplementedError("TODO: 实现细节库加载")


def get_random_details(n: int = 3,
                       scene_type: str | None = None) -> list[str]:
    """
    随机获取 N 个世界观细节。

    Args:
        n: 需要获取的细节数量
        scene_type: 场景类型（"战斗"、"日常"、"对话"等），
                    为 None 则从所有类型中随机

    Returns:
        list[str]: 细节描述列表
    """
    raise NotImplementedError("TODO: 实现随机细节获取")


# ── 注入 ────────────────────────────────────────────────────────────

def inject_details(scene_text: str, scene_type: str,
                   details: list[str] | None = None) -> str:
    """
    将世界观细节注入场景描写中。

    Args:
        scene_text: 场景描写的原始文本
        scene_type: 场景类型
        details: 要注入的细节列表，为 None 时自动获取

    Returns:
        str: 注入了细节的场景文本

    实现原则:
      - 不要在每个段落都塞细节（会变成导游手册）
      - 每 300-500 字嵌入一个细节即可
      - 细节要服务于当前氛围：黑暗场景用触觉/听觉 > 视觉
      - 战斗场景只嵌入与战斗相关的细节
    """
    raise NotImplementedError("TODO: 实现细节注入")


def build_detail_prompt(scene_type: str, location: str) -> str:
    """
    生成供 draft_chapter.py 使用的世界细节 prompt 片段。

    返回一段文本，描述当前场景/地点中"可以用上的感官细节"，
    附加到 draft_chapter.py 的 prompt 中。

    Args:
        scene_type: 场景类型
        location: 场景地点

    Returns:
        str: 要追加到 prompt 的细节指导文本
    """
    raise NotImplementedError("TODO: 实现细节 prompt 生成")
