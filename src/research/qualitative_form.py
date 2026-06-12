"""定性研究表单本地存取。

TECH_DESIGN 6.1：每只股票一个 JSON，存放在 data/research/<code>.json。
这些字段来自 PRD F3.2 / STRATEGY.md 四维 Checklist 中需要人工判断的部分。
"""

import json
from copy import deepcopy
from datetime import datetime
from pathlib import Path

from src.config import RESEARCH_DIR as _DEFAULT_RESEARCH_DIR
from src.data_layer.codes import normalize

RESEARCH_DIR = _DEFAULT_RESEARCH_DIR


def empty_template(code: str) -> dict:
    """返回字段齐全的空定性研究模板。

    参数:
        code: 6 位股票代码

    返回:
        dict，包含公司、行业与备注三组定性字段；文本为空，选择项为空字符串。
    """
    normalized = normalize(code)
    return {
        "code": normalized,
        "updated_at": "",
        "company": {
            "mission_vision": "",
            "core_products": "",
            "pricing_power": "",
            "market_analysis": "",
            "ownership": "",
        },
        "industry": {
            "cycle": "",
            "competition": "",
            "chain_position": "",
            "bargaining_power": "",
        },
        "notes": {
            "risks": "",
            "open_questions": "",
            "summary": "",
        },
    }


def load_research(code: str) -> dict:
    """读取定性研究表单。

    参数:
        code: 6 位股票代码

    返回:
        dict。若文件不存在或字段缺失，返回合并后的空模板，保证 UI 字段齐全。
    """
    path = _research_path(code)
    template = empty_template(code)
    if not path.exists():
        return template

    try:
        with path.open("r", encoding="utf-8") as file:
            saved = json.load(file)
    except (json.JSONDecodeError, OSError):
        return template

    if not isinstance(saved, dict):
        return template

    return _deep_merge(template, saved)


def save_research(code: str, data: dict) -> None:
    """保存定性研究表单。

    参数:
        code: 6 位股票代码
        data: 待保存表单数据

    返回:
        None。写入 data/research/<code>.json，并更新 updated_at。
    """
    normalized = normalize(code)
    merged = _deep_merge(empty_template(normalized), data)
    merged["code"] = normalized
    merged["updated_at"] = datetime.now().isoformat(timespec="seconds")

    path = _research_path(normalized)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(merged, file, ensure_ascii=False, indent=2)


def _research_path(code: str) -> Path:
    """生成定性研究 JSON 路径。"""
    return Path(RESEARCH_DIR) / f"{normalize(code)}.json"


def _deep_merge(base: dict, override: dict) -> dict:
    """递归合并字典，保留模板中已有字段。"""
    result = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result
