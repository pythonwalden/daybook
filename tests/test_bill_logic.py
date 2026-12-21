from datetime import date, datetime

from diary_app.bill_logic import BillState, COL_B, COL_C, COL_D, COL_E, plan_writes
from diary_app.models import Expense

STATE = BillState(
    b_dates={2: date(2026, 9, 19), 4: date(2026, 9, 20)},  # 2 行起是 9-19 块，4 行起是 9-20 块
    last_row=6,
    date_fmt_row=4,
)
ENTRIES = [Expense("午餐", 13.0), Expense("打车", 10.0, "机场")]


def test_empty_entries_no_writes():
    plan = plan_writes([], date(2026, 9, 21), STATE)
    assert plan.writes == [] and plan.insert_row == 0


def test_same_last_date_append_b_empty():
    plan = plan_writes(ENTRIES, date(2026, 9, 20), STATE)
    assert plan.insert_row == 0 and plan.b_format_row == 0
    assert (COL_B, 7) not in [(c, r) for r, c, _ in plan.writes]  # B 列无写入
    assert plan.writes == [
        (7, COL_C, "午餐"), (7, COL_D, 13.0),
        (8, COL_C, "打车"), (8, COL_D, 10.0), (8, COL_E, "机场"),
    ]


def test_new_date_appends_with_datetime_and_format():
    plan = plan_writes(ENTRIES, date(2026, 9, 21), STATE)
    assert plan.insert_row == 0
    assert plan.b_format_row == 4
    assert plan.writes[0] == (7, COL_B, datetime(2026, 9, 21))
    assert plan.writes[1] == (7, COL_C, "午餐")
    assert plan.writes[4] == (8, COL_D, 10.0)


def test_historical_existing_block_inserts_before_next():
    plan = plan_writes(ENTRIES, date(2026, 9, 19), STATE)
    assert (plan.insert_row, plan.insert_count) == (4, 2)
    assert plan.writes[0] == (4, COL_C, "午餐")       # B 列留空，归属已有块
    assert plan.writes[3] == (5, COL_D, 10.0)
    assert plan.insert_reason == "append_history"      # 日期已存在：追加无需确认


def test_historical_missing_block_inserts_in_order():
    plan = plan_writes(ENTRIES, date(2026, 9, 18), STATE)  # 比 9-19 还早
    assert (plan.insert_row, plan.insert_count) == (2, 2)  # 插在第一个块之前
    assert plan.writes[0] == (2, COL_B, datetime(2026, 9, 18))  # 新块首行必须写日期
    assert plan.writes[1] == (2, COL_C, "午餐")
    assert plan.b_format_row == 4
    assert plan.insert_reason == "missing"             # 日期不存在：需用户确认


def test_historical_middle_missing_block():
    state = BillState(b_dates={2: date(2026, 9, 19), 5: date(2026, 9, 21)},
                      last_row=7, date_fmt_row=5)
    plan = plan_writes([Expense("咖啡", 12.0)], date(2026, 9, 20), state)
    assert (plan.insert_row, plan.insert_count) == (5, 1)  # 插在 9-21 块之前
    assert plan.writes[0] == (5, COL_B, datetime(2026, 9, 20))
    assert plan.b_format_row == 5


def test_no_reason_for_normal_branches():
    assert plan_writes(ENTRIES, date(2026, 9, 20), STATE).insert_reason == ""
    assert plan_writes(ENTRIES, date(2026, 9, 21), STATE).insert_reason == ""
