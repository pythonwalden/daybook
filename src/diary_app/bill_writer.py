from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

import win32com.client as win32
from pywintypes import com_error

from .bill_logic import BillState, COL_B, plan_writes

XLS_EPOCH = datetime(1899, 12, 30)
XLSHEET_NAME = "主页"


class BillWriteError(Exception):
    """账单写入失败（文件占用、WPS 不可用、写入报错等）"""


def _safe(fn) -> None:
    """Close/Quit 在实例已死或被共享时可能再抛 com_error，吞掉即可。"""
    try:
        fn()
    except com_error:
        pass


def _to_date(v) -> date | None:
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, (int, float)):
        return (XLS_EPOCH + timedelta(days=float(v))).date()
    return None


def com_value(v):
    """datetime → xls 序列值(float)。pywin32 写 datetime 会做时区转换（UTC+8 少 8 小时，
    9-21 00:00 落表成 9-20 16:00），float 则原样无损。"""
    if isinstance(v, datetime):
        return float((v - XLS_EPOCH).days)
    return v


class BillWriter:
    def __init__(self, path: Path):
        self.path = Path(path)

    def _open(self):
        # DispatchEx 强制新实例：附着到用户已开的 WPS 会把用户的窗口一起 Quit 掉
        try:
            app = win32.DispatchEx("Ket.Application")
        except com_error as e:
            raise BillWriteError("无法启动 WPS 表格（Ket.Application），请确认 WPS 已安装") from e
        try:
            app.Visible = False
            app.DisplayAlerts = False
            wb = app.Workbooks.Open(str(self.path))
            if getattr(wb, "ReadOnly", False):
                _safe(lambda: wb.Close(SaveChanges=False))
                _safe(app.Quit)
                raise BillWriteError("账单表正被其他 WPS 窗口占用（以只读方式打开），请先关闭账单表后重试")
        except com_error as e:
            _safe(app.Quit)
            raise BillWriteError("无法打开账单表，请确认文件存在且未被锁定后重试") from e
        return app, wb

    def read_state(self) -> BillState:
        app, wb = self._open()
        try:
            ws = wb.Worksheets(XLSHEET_NAME)
            rng = ws.UsedRange
            vals = rng.Value
            if not isinstance(vals, tuple):
                vals = ((vals,),)
            elif vals and not isinstance(vals[0], tuple):
                vals = (vals,)
            r0, c0 = rng.Row, rng.Column
            b_idx, c_idx, d_idx = 2 - c0, 3 - c0, 4 - c0
            b_dates: dict[int, date] = {}
            last_row, fmt_row = 1, 0
            for i, row in enumerate(vals):
                r = r0 + i
                b = row[b_idx] if 0 <= b_idx < len(row) else None
                c = row[c_idx] if 0 <= c_idx < len(row) else None
                d = row[d_idx] if 0 <= d_idx < len(row) else None
                dt = _to_date(b)
                if dt is not None:
                    b_dates[r] = dt
                    fmt_row = r
                if b not in (None, "") or c not in (None, "") or d not in (None, ""):
                    last_row = max(last_row, r)
            return BillState(b_dates=b_dates, last_row=last_row, date_fmt_row=fmt_row)
        except com_error as e:
            raise BillWriteError(f"读取账单表失败：{e}") from e
        finally:
            _safe(lambda: wb.Close(SaveChanges=False))
            _safe(app.Quit)

    def apply(self, plan) -> int:
        app, wb = self._open()
        try:
            ws = wb.Worksheets(XLSHEET_NAME)
            if plan.insert_row:
                ws.Rows(f"{plan.insert_row}:{plan.insert_row + plan.insert_count - 1}").Insert()
            for row, col, value in plan.writes:
                ws.Cells(row, col).Value = com_value(value)
            if plan.b_format_row:
                src_fmt = ws.Cells(plan.b_format_row, COL_B).NumberFormat
                for row, col, _ in plan.writes:
                    if col == COL_B and ws.Cells(row, COL_B).NumberFormat != src_fmt:
                        ws.Cells(row, COL_B).NumberFormat = src_fmt
            wb.Save()
            return len({r for r, _, _ in plan.writes})
        except com_error as e:
            raise BillWriteError(f"写入账单表失败（未保存本次修改）：{e}") from e
        finally:
            _safe(lambda: wb.Close(SaveChanges=False))
            _safe(app.Quit)

    def write_day(self, entries, target_date: date) -> int:
        state = self.read_state()
        plan = plan_writes(entries, target_date, state)
        if not plan.writes:
            return 0
        return self.apply(plan)
