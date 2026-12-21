from pathlib import Path

from diary_app import config


def test_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CONFIG_PATH", tmp_path / "cfg.json")
    config.save_config({"bill_path": r"D:\x\账单表.xls"})
    assert config.load_config() == {"bill_path": r"D:\x\账单表.xls"}


def test_default_when_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CONFIG_PATH", tmp_path / "nope.json")
    monkeypatch.delenv("DAYBOOK_BILL_PATH", raising=False)
    cfg = config.load_config()
    assert cfg["bill_path"] == str(Path.home() / "Documents" / "daybook" / "账单表.xls")


def test_bill_path_env_used_when_config_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CONFIG_PATH", tmp_path / "nope.json")
    monkeypatch.setenv("DAYBOOK_BILL_PATH", str(tmp_path / "custom" / "账单表.xls"))
    assert config.load_config()["bill_path"] == str(tmp_path / "custom" / "账单表.xls")


def test_diary_path_derived():
    assert config.diary_path_of(Path(r"C:\表格\账单表.xls")) == Path(r"C:\表格\日记.txt")
