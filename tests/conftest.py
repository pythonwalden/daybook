import pytest

from diary_app import config
from diary_app.controller import WriteResult


class FakeController:
    def __init__(self, bill_path, diary_path, writer_factory=None):
        self.bill_path = bill_path
        self.diary_path = diary_path
        self.calls = []

    def run(self, day, confirm_insert=None):
        self.calls.append((day, confirm_insert))
        return WriteResult(bill_ok=True, bill_rows=len(day.bill_items()), diary_ok=True)


@pytest.fixture
def win(qtbot, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "load_config", lambda: {"bill_path": str(tmp_path / "账单表.xls")})
    import diary_app.ui.main_window as mw
    monkeypatch.setattr(mw, "WriteController", FakeController)
    w = mw.MainWindow()
    qtbot.addWidget(w)
    return w
