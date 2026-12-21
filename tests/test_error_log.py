import sys

from diary_app.error_log import install_excepthook


def test_excepthook_writes_log(tmp_path):
    log = tmp_path / "error.log"
    install_excepthook(log)
    try:
        raise ValueError("炸了")
    except ValueError:
        sys.excepthook(*sys.exc_info())
    assert "ValueError" in log.read_text(encoding="utf-8") and "炸了" in log.read_text(encoding="utf-8")
