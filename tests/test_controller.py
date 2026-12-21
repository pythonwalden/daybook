from datetime import date
from pathlib import Path

from diary_app.bill_logic import BillState
from diary_app.bill_writer import BillWriteError
from diary_app.controller import WriteController
from tests.test_models import make_day


class FakeWriter:
    def __init__(self, fail=False):
        self.fail = fail
        self.plans = []

    def read_state(self):
        return BillState(b_dates={2: date(2026, 9, 20)}, last_row=3, date_fmt_row=2)

    def apply(self, plan):
        if self.fail:
            raise BillWriteError("boom")
        self.plans.append(plan)
        return len({r for r, _, _ in plan.writes})


def make_controller(tmp_path, fail=False):
    bill = tmp_path / "账单表.xls"
    bill.write_bytes(b"x")  # 备份源文件
    diary = tmp_path / "日记.txt"
    ctl = WriteController(bill, diary, writer_factory=lambda p: FakeWriter(fail))
    return ctl, diary, bill


def test_success_writes_bill_and_diary(tmp_path):
    ctl, diary, bill = make_controller(tmp_path)
    res = ctl.run(make_day(day=date(2026, 9, 21)))
    assert res.bill_ok and res.bill_rows == 5          # 午餐/晚餐-麻辣烫/洗澡/喝水/打车
    assert res.diary_ok and "2026年9月21日" in diary.read_text(encoding="utf-8")
    assert res.backup_path is not None and res.backup_path.exists()
    assert res.missing_file is False


def test_bill_fail_diary_still_writes(tmp_path):
    ctl, diary, _ = make_controller(tmp_path, fail=True)
    res = ctl.run(make_day(day=date(2026, 9, 21)))
    assert res.bill_ok is False and "boom" in res.bill_error
    assert res.diary_ok is True


def test_diary_replaced_flag(tmp_path):
    ctl, _, _ = make_controller(tmp_path)
    res1 = ctl.run(make_day(day=date(2026, 9, 21), learned="第一次"))
    assert res1.diary_replaced is False
    res2 = ctl.run(make_day(day=date(2026, 9, 21), learned="第二次"))
    assert res2.diary_replaced is True


def test_missing_file(tmp_path):
    ctl = WriteController(tmp_path / "不存在.xls", tmp_path / "日记.txt",
                          writer_factory=lambda p: FakeWriter())
    res = ctl.run(make_day(day=date(2026, 9, 21)))
    assert res.missing_file is True and res.bill_ok is False


def test_cancel_historical_insert(tmp_path):
    ctl, diary, _ = make_controller(tmp_path)
    asked = []

    def confirm(row, count):
        asked.append((row, count))
        return False

    res = ctl.run(make_day(day=date(2026, 9, 19)), confirm_insert=confirm)  # 状态里只有 9-20 → 插行分支
    assert asked and res.bill_ok is False and "取消" in res.bill_error
    assert res.diary_ok is True


def test_confirm_historical_insert_applies(tmp_path):
    ctl, _, bill = make_controller(tmp_path)
    res = ctl.run(make_day(day=date(2026, 9, 19)), confirm_insert=lambda r, c: True)
    assert res.bill_ok is True
    assert ctl._writer.plans[0].insert_row == 2        # 插在唯一块之前


def test_date_exists_no_confirm_asked(tmp_path):
    bill = tmp_path / "账单表.xls"
    bill.write_bytes(b"x")
    ctl = WriteController(bill, tmp_path / "日记.txt", writer_factory=lambda p: FakeWriterWithTwoBlocks())
    asked = []

    res = ctl.run(make_day(day=date(2026, 9, 19)), confirm_insert=lambda r, c: asked.append((r, c)) or False)
    assert asked == []                                 # 日期已存在 → 不询问
    assert res.bill_ok is True


class FakeWriterWithTwoBlocks(FakeWriter):
    def read_state(self):
        return BillState(b_dates={2: date(2026, 9, 19), 5: date(2026, 9, 21)},
                         last_row=6, date_fmt_row=2)
