from __future__ import annotations

import sys
import traceback
from pathlib import Path


def install_excepthook(log_path: Path) -> None:
    """未捕获异常写入日志文件（exe --windowed 没有 stderr，异常不能静默消失）。"""

    def hook(tp, val, tb) -> None:
        try:
            with open(log_path, "a", encoding="utf-8") as f:
                f.write("".join(traceback.format_exception(tp, val, tb)))
        except OSError:
            pass

    sys.excepthook = hook
