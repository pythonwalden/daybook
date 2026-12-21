from __future__ import annotations

import shutil
from pathlib import Path


def backup_file(src: Path) -> Path:
    """写入前备份：固定文件名 账单表_备份.xls，每次覆盖，只保留最新一份。"""
    src = Path(src)
    dst = src.parent / f"{src.stem}_备份{src.suffix}"
    shutil.copy2(src, dst)
    return dst
