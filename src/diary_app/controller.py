from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .backup import backup_file
from .bill_logic import plan_writes
from .bill_writer import BillWriter, BillWriteError
from .diary_writer import append_or_replace, render_day
from .models import DayEntry


@dataclass
class WriteResult:
    bill_ok: bool = False
    bill_rows: int = 0
    bill_error: str = ""
    diary_ok: bool = False
    diary_error: str = ""
    diary_replaced: bool = False
    backup_path: Path | None = None
    missing_file: bool = False


class WriteController:
    def __init__(self, bill_path: Path, diary_path: Path,
                 writer_factory=BillWriter):
        self.bill_path = Path(bill_path)
        self.diary_path = Path(diary_path)
        self.writer_factory = writer_factory
        self._writer = None

    def run(self, day: DayEntry, confirm_insert=None) -> WriteResult:
        res = WriteResult()
        try:
            res.backup_path = backup_file(self.bill_path)
        except FileNotFoundError:
            res.missing_file = True
            return res
        except OSError as e:
            res.bill_error = f"备份失败：{e}"
            self._write_diary(day, res)
            return res

        try:
            self._writer = self.writer_factory(self.bill_path)
            state = self._writer.read_state()
            plan = plan_writes(day.bill_items(), day.day, state)
            need_confirm = plan.insert_reason == "missing"
            if need_confirm and confirm_insert is not None and not confirm_insert(plan.insert_row, plan.insert_count):
                res.bill_error = "已取消写入历史日期"
            else:
                res.bill_rows = self._writer.apply(plan)
                res.bill_ok = True
        except (BillWriteError, OSError) as e:
            res.bill_error = str(e)
        self._write_diary(day, res)
        return res

    def _write_diary(self, day: DayEntry, res: WriteResult) -> None:
        try:
            res.diary_replaced = append_or_replace(self.diary_path, render_day(day))
            res.diary_ok = True
        except OSError as e:
            res.diary_error = str(e)
