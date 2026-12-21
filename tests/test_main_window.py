from datetime import date
from pathlib import Path

from PySide6.QtCore import QDate, Qt

from PySide6.QtWidgets import QMessageBox


def test_pages_and_navigation(qtbot, win):
    assert win.stack.count() == 7
    qtbot.mouseClick(win.next_btn, Qt.MouseButton.LeftButton)
    assert win.stack.currentIndex() == 1


def test_date_edit_caps_today(qtbot, win):
    win.date_edit.setDate(QDate.currentDate().addDays(1))   # 未来日期被上限挡住
    assert win.selected_date() == date.today()


def test_shower_answer_advances(qtbot, win):
    win.stack.setCurrentIndex(1)
    qtbot.mouseClick(win.shower_page.yes, Qt.MouseButton.LeftButton)
    assert win.stack.currentIndex() == 2                    # 点完自动下一题


def test_write_button_busy_during_run(qtbot, win):
    states = []
    orig = win.controller.run

    def spy(day, confirm_insert=None):
        states.append((win.next_btn.isEnabled(), win.next_btn.text()))
        return orig(day, confirm_insert)

    win.controller.run = spy
    win.stack.setCurrentIndex(5)                             # 确认页，下一题=写日记
    qtbot.mouseClick(win.next_btn, Qt.MouseButton.LeftButton)
    assert states == [(False, "写入中…")]                   # 写入期间按钮禁用并提示
    assert win.next_btn.isEnabled()                         # 完成后恢复


def test_result_page_shows_success_and_paths(qtbot, win):
    from diary_app.controller import WriteResult
    bill = Path(r"C:\x\账单表.xls")
    diary = Path(r"C:\x\日记.txt")
    win.result_page.load(WriteResult(bill_ok=True, bill_rows=5, diary_ok=True), diary, bill)
    assert "写入成功" in win.result_page.title_label.text()
    assert str(bill) in win.result_page.bill_label.text()
    assert str(diary) in win.result_page.diary_label.text()


def test_collect_day(qtbot, win):
    win.meal_rows["lunch"].amount.setText("13")
    win.shower_page.yes.setChecked(True)
    win.others_page._add_row("打球"); win.others_page._rows[-1].amount.setText("9")
    day = win.collect_day()
    assert day.meals["lunch"] == ("", 13.0)
    assert day.shower is True
    assert [(e.name, e.amount) for e in day.bill_items()] == [
        ("午餐", 13.0), ("洗澡", 2.0), ("喝水", 1.0), ("打球", 9.0)]


def test_confirm_blocked_on_invalid(qtbot, win, monkeypatch):
    win.stack.setCurrentIndex(5)
    win.meal_rows["lunch"].amount.setText("-1")
    warned = []
    monkeypatch.setattr("diary_app.ui.main_window.QMessageBox.warning",
                        lambda *a, **k: warned.append(a))
    win._on_write()
    assert warned
    assert win.stack.currentIndex() == 5               # 没跳到结果页
    assert win.controller.calls == []                  # 没有执行写入


def test_write_runs_controller(qtbot, win, monkeypatch):
    win.meal_rows["lunch"].amount.setText("13")
    win.stack.setCurrentIndex(5)
    win.confirm_page.load(win.collect_day())
    monkeypatch.setattr("diary_app.ui.main_window.QMessageBox.question",
                        lambda *a, **k: QMessageBox.StandardButton.Yes)
    win._on_write()
    assert win.stack.currentIndex() == 6               # 结果页
    assert len(win.controller.calls) == 1
    assert win.controller.calls[0][1] is not None      # confirm_insert 回调已传入
