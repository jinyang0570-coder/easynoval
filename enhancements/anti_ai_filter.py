"""
anti_ai_filter.py — 反 AI 套话过滤

功能:
  检测并移除/替换 AI 生成文本中的高频套话表达，
  大幅降低"AI味"，提升文本的自然度和可读性。

参考来源: 中文网文社区反 AI 味经验
  - 小红书/知乎/B站 大量作者分享的"AI 套话清单"
  - 网文编辑总结的"一眼AI"句式

设计思路:
  提供两级过滤:
    1. 禁用级 (BANNED): 出现即替换或删除，无论上下文
    2. 限用级 (RESTRICTED): 每章允许使用有限次数

  词库可扩展: 社区总结的 AI 套话持续更新中。
  通过 add_custom_rules() 可以追加自定义规则。

示例规则来源（知乎/B站网文作者社区）:
  原文: "一股寒意从他的脊背升起"
  问题: "一股X感/感"结构是 AI 招牌句式
  替换: "他后背一凉"

  原文: "他忍不住想到"
  问题: "忍不住"滥用
  替换: 直接删除（用上下文表达）

  原文: "就在这时，突然——"
  问题: 每章结尾公式化悬念
  替换: 限用，改用留白式结尾

  原文: "空气仿佛凝固了"
  问题: 路人皆知的高频 AI 描写
  替换: 改用具体感官（"没人说话。连呼吸声都消失了。"）
"""

import re
from pathlib import Path

from api import BASE_DIR

# ── 禁用级（出现即处理）─────────────────────────────────────────────
BANNED_PATTERNS: list[tuple[str, str, str]] = [
    # (模式, 类型, 替换建议)
    (r"一股[^。，]{1,10}[感觉]", "AI套话-感官", "删除或改写为具体描写"),
    (r"[他她它]忍不住[^。，]{1,15}", "AI套话-心理", "删除'忍不住'，直接写行为"),
    (r"空气[仿佛似乎]凝固", "AI套话-氛围", "改写为具体感官细节"),
    (r"某种[^。，]{1,8}的[感觉情绪]", "AI套话-模糊", "直接命名情绪，或用行为展示"),
    (r"[他她]还没来得及反应", "AI套话-拖延", "直接写结果，不要铺垫"),
    (r"[他她]感到[^。，]{1,20}", "AI套话-转述", "删除'感到'，直接展示"),
    (r"[他她]意识到[^。，]{1,20}", "AI套话-转述", "删除'意识到'，用行动暗示"),
    (r"仿佛[^。，]{1,20}一般", "AI套话-比喻", "改写为直接用"像"或删除"),
    (r"[他她]的瞳孔[猛然骤][然地]收缩", "AI套话-反应", "改写为具体反应"),
    (r"一种[^。，]{1,15}感[^。，]{0,5}[涌升蔓袭]", "AI套话-感受", "删除或改写"),
]

# ── 限用级（每章限用次数）─────────────────────────────────────────
RESTRICTED_PATTERNS: list[tuple[str, str, int]] = [
    # (模式, 类型, 每章最大允许次数)
    (r"就在这时[，,]", "过渡-突然", 1),
    (r"[突忽][然地]", "过渡-突然", 2),
    (r"[他她]心想[，:]", "心理-心想", 1),
    (r"[他她]深吸一口气", "动作-呼吸", 2),
    (r"[他她]皱[了起][眉头]", "动作-皱眉", 2),
    (r"[他她]摇了摇[头]", "动作-摇头", 3),
    (r"[他她]点了点[头]", "动作-点头", 3),
    (r"[他她]愣[了住]", "动作-发愣", 2),
    (r"就在这时", "悬念-这时", 1),
]


class AntiAIFilter:
    """反 AI 套话过滤器。"""

    def __init__(self):
        self.custom_banned: list[tuple[str, str, str]] = []
        self.custom_restricted: list[tuple[str, str, int]] = []

    # ── 规则管理 ────────────────────────────────────────────────────

    def add_banned(self, pattern: str, label: str, suggestion: str):
        """追加禁用规则。"""
        self.custom_banned.append((pattern, label, suggestion))

    def add_restricted(self, pattern: str, label: str, max_count: int):
        """追加限用规则。"""
        self.custom_restricted.append((pattern, label, max_count))

    # ── 核心检测 ────────────────────────────────────────────────────

    def scan_text(self, text: str) -> dict:
        """
        扫描文本，返回所有违规命中。

        Args:
            text: 待扫描文本

        Returns:
            dict: {
              "banned_hits": [{"pattern": "...", "label": "...",
                               "match": "命中文本", "position": N}],
              "restricted_hits": [{"pattern": "...", "label": "...",
                                   "match": "命中文本", "count_in_chapter": N}],
              "banned_count": N,
              "restricted_count": N,
              "ai_味_score": N (0-100, 越高越像AI)
            }
        """
        raise NotImplementedError("TODO: 实现文本扫描")

    def clean_text(self, text: str) -> str:
        """
        清理文本: 处理禁用级，限制限用级。

        Args:
            text: 输入文本

        Returns:
            str: 清理后的文本
        """
        raise NotImplementedError("TODO: 实现文本清理")


# ── 便捷函数 ────────────────────────────────────────────────────────

def get_default_filter() -> AntiAIFilter:
    """创建默认配置的过滤器实例。"""
    return AntiAIFilter()


def score_ai_taste(text: str) -> int:
    """
    给文本的"AI味"打分 (0-100)。

    Args:
        text: 待评分的文本

    Returns:
        int: AI味评分（越高越像AI）
    """
    raise NotImplementedError("TODO: 实现AI味评分")
