from __future__ import annotations

import json
import os
from pathlib import Path

CONFIG_PATH = Path.home() / ".diary_app_config.json"
DEFAULT_DIR = Path.home() / "Documents" / "daybook"


def load_config() -> dict:
    if CONFIG_PATH.exists():
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    if os.environ.get("DAYBOOK_BILL_PATH"):
        return {"bill_path": os.environ["DAYBOOK_BILL_PATH"]}
    return {"bill_path": str(DEFAULT_DIR / "账单表.xls")}


def save_config(cfg: dict) -> None:
    CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def diary_path_of(bill_path: Path) -> Path:
    return bill_path.parent / "日记.txt"
