"""定性研究表单存取单元测试。

对应 src/research/qualitative_form.py。
使用 tmp_path，禁止写入真实 data/research 目录。
"""

from src.research import qualitative_form


def test_load_research_missing_returns_template(tmp_path, monkeypatch):
    """文件不存在时返回字段齐全的空模板。"""
    monkeypatch.setattr(qualitative_form, "RESEARCH_DIR", tmp_path)

    data = qualitative_form.load_research("600519")

    assert data["code"] == "600519"
    assert data["company"]["mission_vision"] == ""
    assert data["industry"]["competition"] == ""
    assert data["notes"]["summary"] == ""


def test_save_load_update_round_trip(tmp_path, monkeypatch):
    """存→读→改→读应完整往返。"""
    monkeypatch.setattr(qualitative_form, "RESEARCH_DIR", tmp_path)

    qualitative_form.save_research(
        "600519",
        {
            "company": {
                "mission_vision": "做世界一流企业",
                "pricing_power": "是",
            },
            "industry": {
                "competition": "一超多强",
                "chain_position": "后端",
            },
        },
    )
    first = qualitative_form.load_research("600519")

    assert first["company"]["mission_vision"] == "做世界一流企业"
    assert first["company"]["pricing_power"] == "是"
    assert first["industry"]["competition"] == "一超多强"
    assert first["updated_at"]

    qualitative_form.save_research(
        "600519",
        {
            "company": {
                "mission_vision": "更新后的使命",
            },
            "notes": {
                "summary": "等待年报验证",
            },
        },
    )
    second = qualitative_form.load_research("600519")

    assert second["company"]["mission_vision"] == "更新后的使命"
    assert second["notes"]["summary"] == "等待年报验证"
    assert (tmp_path / "600519.json").exists()
