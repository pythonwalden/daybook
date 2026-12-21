import os
import shutil
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from diary_app.bill_logic import plan_writes
from diary_app.bill_writer import BillWriter, BillWriteError, _to_date
from diary_app.models import Expense

_test_bill = os.environ.get("DAYBOOK_WPS_TEST_BILL")
REAL_BILL = Path(_test_bill) if _test_bill else None
_needs_real_bill = pytest.mark.skipif(
    REAL_BILL is None or not REAL_BILL.exists(),
    reason="set DAYBOOK_WPS_TEST_BILL to run WPS integration tests",
)


def test_to_date_from_serial():
    epoch = datetime(1899, 12, 30)
    serial = (datetime(2026, 9, 20) - epoch).total_seconds() / 86400
    assert _to_date(serial) == date(2026, 9, 20)


def test_to_date_none_for_text():
    assert _to_date("") is None
    assert _to_date("序号") is None


def test_com_value_converts_datetime_to_serial():
    from diary_app.bill_writer import XLS_EPOCH, com_value
    days = float((datetime(2026, 9, 21) - XLS_EPOCH).days)
    v = com_value(datetime(2026, 9, 21))
    assert isinstance(v, float) and v == days == 46286.0
    assert com_value("午餐") == "午餐"              # 非日期原样透传
    assert com_value(13.0) == 13.0
    assert com_value(None) is None


@pytest.mark.integration
@_needs_real_bill
def test_open_fails_when_file_locked_by_wps(tmp_path):
    """副本被另一个 WPS 实例占用时，必须报错而不是附着到占用者实例。"""
    import win32com.client as win32
    dst = tmp_path / "账单表.xls"
    shutil.copy2(REAL_BILL, dst)
    holder = win32.DispatchEx("Ket.Application")
    holder.Visible = False
    wb = holder.Workbooks.Open(str(dst))
    try:
        with pytest.raises(BillWriteError, match="关闭"):
            BillWriter(dst).read_state()
    finally:
        wb.Close(False)
        holder.Quit()


def _snapshot(path: Path):
    import xlrd
    s = xlrd.open_workbook(path).sheet_by_index(0)
    return [[s.cell_value(r, c) for c in range(s.ncols)] for r in range(s.nrows)]


@pytest.mark.integration
@_needs_real_bill
def test_write_on_copy_new_date(tmp_path):
    """在真实文件的副本上写入新日期（最大日期+365天，保证不存在），验证行内容、B 列序列值、A/F+ 列零变化。"""
    dst = tmp_path / "账单表.xls"
    shutil.copy2(REAL_BILL, dst)
    before = _snapshot(dst)

    w = BillWriter(dst)
    target = max(w.read_state().b_dates.values()) + timedelta(days=365)
    n = w.write_day([Expense("午餐", 13.0), Expense("打车", 10.0, "机场")], target)
    assert n == 2

    after = _snapshot(dst)
    assert len(after) == len(before) + 2
    assert after[: len(before)] == before                      # 原有所有行（含 A 列、F+ 日程区）逐格不变
    new_rows = after[len(before):]
    assert [r[2] for r in new_rows] == ["午餐", "打车"]          # C 列
    assert [r[3] for r in new_rows] == [13.0, 10.0]             # D 列
    assert new_rows[1][4] == "机场"                              # E 列备注
    expected_days = float((target - date(1899, 12, 30)).days)
    assert new_rows[0][1] == expected_days                      # B 列日期=整数序列值（无时区偏移）
    assert new_rows[1][1] in ("", None)                         # 同块第二行 B 留空


@pytest.mark.integration
@_needs_real_bill
def test_write_on_copy_same_day_appends_after_block(tmp_path):
    """同日补写：新行追加到最后一个块尾部，B 留空，原有行（含 F+ 日程区）逐格不变。"""
    dst = tmp_path / "账单表.xls"
    shutil.copy2(REAL_BILL, dst)
    before = _snapshot(dst)

    w = BillWriter(dst)
    last_date = max(w.read_state().b_dates.values())
    n = w.write_day([Expense("咖啡", 12.0)], last_date)
    assert n == 1

    after = _snapshot(dst)
    assert len(after) == len(before) + 1
    assert after[: len(before)] == before                      # 原有所有行逐格不变
    new = after[-1]
    assert new[2] == "咖啡" and new[3] == 12.0                  # C/D
    assert new[1] in ("", None)                                 # 同块 B 留空


@pytest.mark.integration
@_needs_real_bill
def test_write_on_copy_historical_insert_shifts_rows(tmp_path):
    """历史日期插行：新块插在正确位置，之后的内容整体下移，之前的行逐格不变。"""
    dst = tmp_path / "账单表.xls"
    shutil.copy2(REAL_BILL, dst)
    before = _snapshot(dst)

    w = BillWriter(dst)
    state = w.read_state()
    target = max(state.b_dates.values()) - timedelta(days=1)
    plan = plan_writes([Expense("午餐", 13.0)], target, state)
    assert plan.insert_row > 0
    assert w.apply(plan) == 1

    after = _snapshot(dst)
    assert len(after) == len(before) + 1
    ins = plan.insert_row - 1                                   # 0 基插入位置
    assert after[:ins] == before[:ins]                          # 插入点之前逐格不变
    new = after[ins]
    assert new[2] == "午餐" and new[3] == 13.0                  # C/D
    assert after[ins + 1:] == before[ins:]                      # 之后内容整体平移
    if plan.insert_reason == "missing":
        assert new[1] not in ("", None)                         # B 写了日期
    else:
        assert new[1] in ("", None)                             # 历史块补写 B 留空
