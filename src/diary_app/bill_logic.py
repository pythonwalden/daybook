from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime

from .models import Expense

COL_B, COL_C, COL_D, COL_E = 2, 3, 4, 5


@dataclass
class BillState:
    b_dates: dict[int, date]   # 行号 → B 列日期（仅非空行）
    last_row: int              # B/C/D 最后一个非空行
    date_fmt_row: int          # 最后一个日期行（复制其日期显示格式）


@dataclass
class WritePlan:
    writes: list[tuple[int, int, object]] = field(default_factory=list)  # (行, 列, 值)
    insert_row: int = 0         # 0 = 不插行；否则在该行前插入 insert_count 行
    insert_count: int = 0
    b_format_row: int = 0       # 新写 B 列日期时参照格式所在行；0 = 无
    insert_reason: str = ""     # "missing" = 日期缺失插行 / "append_history" = 历史块后插行 / "" = 不插行


def plan_writes(entries: list[Expense], target_date: date, state: BillState) -> WritePlan:
    plan = WritePlan()
    if not entries or not state.b_dates:
        return plan

    def put(first_row: int, b_value) -> None:
        if b_value is not None:
            plan.writes.append((first_row, COL_B, b_value))
        for i, e in enumerate(entries):
            r = first_row + i
            plan.writes.append((r, COL_C, e.name))
            plan.writes.append((r, COL_D, float(e.amount)))
            if e.remark:
                plan.writes.append((r, COL_E, e.remark))

    by_row = sorted(state.b_dates.items())                     # [(行, 日期)] 按行号升序
    target_rows = [r for r, d in by_row if d == target_date]

    if target_rows:
        my_row = target_rows[-1]
        later_rows = [r for r, _ in by_row if r > my_row]
        if later_rows:                                         # 块后还有其他日期 → 插行
            plan.insert_row = min(later_rows)
            plan.insert_count = len(entries)
            put(plan.insert_row, b_value=None)
            plan.insert_reason = "append_history"
        else:                                                  # 最后一个块 → 直接追加
            put(state.last_row + 1, b_value=None)
    elif all(d < target_date for _, d in by_row):              # 晚于所有日期 → 新日期块
        first = state.last_row + 1
        put(first, b_value=datetime(target_date.year, target_date.month, target_date.day))
        plan.b_format_row = state.date_fmt_row
    else:                                                      # 历史缺失 → 按日期顺序插入
        plan.insert_row = min(r for r, d in by_row if d > target_date)
        plan.insert_count = len(entries)
        put(plan.insert_row, b_value=datetime(target_date.year, target_date.month, target_date.day))
        plan.b_format_row = state.date_fmt_row
        plan.insert_reason = "missing"
    return plan
