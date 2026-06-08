"""
enhancements — easynoval 可插拔增强模块包。

用法:
    from enhancements import get_enabled

    enabled = get_enabled()  # 返回 ["char_card", "anti_ai_filter", ...]
    if "char_card" in enabled:
        from enhancements.char_card import enrich_dialogue

设计原则:
  - 每个模块独立、可插拔，默认关闭
  - 在 config.py 的 ENHANCEMENTS 字典中开关
  - 新增模块只需: 1) 新建 .py 文件 2) 在 ENHANCEMENTS 加一行
  - 模块不修改现有管线代码，只在关键节点"插入"
"""

import importlib
import sys
from pathlib import Path

import config

# 所有已注册的增强模块列表
# 自动从 config.ENHANCEMENTS 中读取
_REGISTERED = {}


def _load_config() -> dict:
    """从 config.py 读取 ENHANCEMENTS 配置。"""
    return getattr(config, "ENHANCEMENTS", {})


def get_enabled() -> list[str]:
    """返回当前启用的所有增强模块名称列表。"""
    cfg = _load_config()
    return [name for name, enabled in cfg.items() if enabled]


def get_module(name: str):
    """懒加载指定模块。"""
    if name not in _REGISTERED:
        try:
            _REGISTERED[name] = importlib.import_module(f"enhancements.{name}")
        except (ImportError, ModuleNotFoundError) as e:
            print(f"⚠️ 增强模块 '{name}' 加载失败: {e}", file=sys.stderr)
            return None
    return _REGISTERED[name]


def get_all_modules() -> dict:
    """返回所有启用的模块实例字典 {name: module}。"""
    result = {}
    for name in get_enabled():
        mod = get_module(name)
        if mod:
            result[name] = mod
    return result


# ── 快捷方式 ───────────────────────────────────────────────────────

def is_enabled(name: str) -> bool:
    """检查某个模块是否启用。"""
    return name in get_enabled()
