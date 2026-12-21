from __future__ import annotations

import math
from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (QCheckBox, QGridLayout, QHBoxLayout, QHeaderView,
                               QLabel, QLineEdit, QPlainTextEdit, QPushButton,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ..controller import WriteResult
from ..diary_writer import render_day
from ..models import Expense, fmt_amount
from .styles import mark_error


class MealRow(QWidget):
    """一行 = 三餐名 + 吃了什么(可空) + 金额 + 「无」"""

    def __init__(self, label: str, parent=None):
        super().__init__(parent)
        self.desc = QLineEdit(); self.desc.setPlaceholderText("吃了什么（可留空）")
        self.amount = QLineEdit(); self.amount.setPlaceholderText("金额")
        self.amount.setFixedWidth(90)
        self.none_btn = QCheckBox("无")
        lay = QHBoxLayout(self); lay.setContentsMargins(0, 0, 0, 0)
        lab = QLabel(label); lab.setFixedWidth(48)
        lay.addWidget(lab); lay.addWidget(self.desc, 1)
        lay.addWidget(self.amount); lay.addWidget(self.none_btn)
        self.none_btn.toggled.connect(self._toggle_none)

    def _toggle_none(self, on: bool) -> None:
        self.desc.setEnabled(not on); self.amount.setEnabled(not on)
        if on:
            self.desc.clear(); self.amount.clear()
            mark_error(self.amount, False)

    def value(self) -> tuple[str, float | None]:
        text = self.amount.text().strip()
        if self.none_btn.isChecked() or not text:
            mark_error(self.amount, False)
            return "", None
        try:
            v = float(text)
        except ValueError:
            mark_error(self.amount, True); return "", None
        if not math.isfinite(v) or v <= 0:
            mark_error(self.amount, True); return "", None
        mark_error(self.amount, False)
        return self.desc.text().strip(), v

    def has_error(self) -> bool:
        text = self.amount.text().strip()
        if self.none_btn.isChecked() or not text:
            return False
        try:
            v = float(text)
        except ValueError:
            return True
        return not math.isfinite(v) or v <= 0


class ShowerPage(QWidget):
    answered = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.yes = QPushButton("洗了"); self.no = QPushButton("没洗")
        for b in (self.yes, self.no):
            b.setCheckable(True); b.setObjectName("choiceBtn")
            b.clicked.connect(self._pick)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("今天洗澡了吗？（洗了记 2 元）"))
        row = QHBoxLayout(); row.addWidget(self.yes); row.addWidget(self.no)
        lay.addLayout(row); lay.addStretch(1)

    def _pick(self) -> None:
        self.yes.setChecked(self.sender() is self.yes)
        self.no.setChecked(self.sender() is self.no)
        self.answered.emit()

    def answer(self) -> bool:
        return self.yes.isChecked()


class ExpenseRow(QWidget):
    def __init__(self, name: str = "", parent=None):
        super().__init__(parent)
        self.name = QLineEdit(name); self.name.setPlaceholderText("项目")
        self.amount = QLineEdit(); self.amount.setPlaceholderText("金额")
        self.amount.setFixedWidth(90)
        self.remark = QLineEdit(); self.remark.setPlaceholderText("备注（可不填）")
        self.remark.setVisible(False)
        self.remark_btn = QPushButton("备注"); self.remark_btn.setObjectName("secondaryBtn")
        self.remark_btn.setFixedWidth(56)
        self.del_btn = QPushButton("×"); self.del_btn.setObjectName("secondaryBtn")
        self.del_btn.setFixedWidth(28)
        lay = QHBoxLayout(self); lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.name, 1); lay.addWidget(self.amount)
        lay.addWidget(self.remark_btn); lay.addWidget(self.remark, 1); lay.addWidget(self.del_btn)
        self.remark_btn.clicked.connect(lambda: self.remark.setVisible(not self.remark.isVisible()))

    def amount_value(self) -> float | None:
        text = self.amount.text().strip()
        if not text:
            mark_error(self.amount, False); return None
        try:
            v = float(text)
        except ValueError:
            mark_error(self.amount, True); return None
        if not math.isfinite(v) or v <= 0:
            mark_error(self.amount, True); return None
        mark_error(self.amount, False); return v

    def is_active(self) -> bool:
        return bool(self.name.text().strip() or self.amount.text().strip()
                    or self.remark.text().strip())

    def is_valid(self) -> bool:
        return bool(self.name.text().strip()) and self.amount_value() is not None

    def expense(self) -> Expense:
        return Expense(self.name.text().strip(), self.amount_value(), self.remark.text().strip())


QUICK: dict[str, list[str]] = {
    "交通": ["打车", "地铁", "骑车", "电瓶车", "车票"],
    "零食饮料": ["咖啡", "饮料", "蛋挞", "面包", "蜜雪冰城", "外卖", "拼好饭"],
    "娱乐": ["打球"],
    "订阅": ["qq音乐", "token", "服务器", "vpn", "话费"],
    "网购/日用": ["pdd", "物资", "湿厕纸"],
}


class OthersPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        holder = QWidget(); grid = QGridLayout(holder); grid.setContentsMargins(0, 0, 0, 0)
        for col, (cat, names) in enumerate(QUICK.items()):
            grid.addWidget(QLabel(cat), 0, col)
            btns = QVBoxLayout()
            for n in names:
                b = QPushButton(n); b.setObjectName("secondaryBtn")
                b.clicked.connect(lambda _=False, name=n: self._add_row(name))
                btns.addWidget(b)
            grid.addLayout(btns, 1, col)
        lay.addWidget(holder)
        self.rows_lay = QVBoxLayout(); lay.addLayout(self.rows_lay)
        add = QPushButton("+ 自定义消费"); add.setObjectName("secondaryBtn")
        add.clicked.connect(lambda: self._add_row())
        lay.addWidget(add); lay.addStretch(1)
        self._rows: list[ExpenseRow] = []

    def _add_row(self, name: str = "") -> None:
        row = ExpenseRow(name)
        row.del_btn.clicked.connect(lambda: self._remove(row))
        self._rows.append(row); self.rows_lay.addWidget(row)

    def _remove(self, row: ExpenseRow) -> None:
        self._rows.remove(row)
        row.setParent(None); row.deleteLater()

    def expenses(self) -> list[Expense]:
        return [r.expense() for r in self._rows if r.is_valid()]

    def bad_rows(self) -> int:
        return sum(1 for r in self._rows if r.is_active() and not r.is_valid())


class TextPage(QWidget):
    def __init__(self, title: str, placeholder: str, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(title))
        self.edit = QPlainTextEdit(); self.edit.setPlaceholderText(placeholder)
        lay.addWidget(self.edit)

    def text(self) -> str:
        return self.edit.toPlainText().strip()


class ConfirmPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        self.summary = QLabel()
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["消费项目", "金额", "备注"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.diary_view = QPlainTextEdit(); self.diary_view.setReadOnly(True)
        lay.addWidget(self.summary); lay.addWidget(self.table); lay.addWidget(self.diary_view)

    def load(self, day) -> None:
        items = day.bill_items()
        self.summary.setText(
            f"{day.day.year}年{day.day.month}月{day.day.day}日，将写入 {len(items)} 行账单：")
        self.table.setRowCount(len(items))
        for i, e in enumerate(items):
            self.table.setItem(i, 0, QTableWidgetItem(e.name))
            self.table.setItem(i, 1, QTableWidgetItem(fmt_amount(e.amount)))
            self.table.setItem(i, 2, QTableWidgetItem(e.remark))
        self.diary_view.setPlainText(render_day(day))


class ResultPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        self.title_label = QLabel(); self.title_label.setObjectName("resultTitle")
        self.bill_label = QLabel(); self.diary_label = QLabel(); self.diary_label.setWordWrap(True)
        lay.addWidget(self.title_label); lay.addWidget(self.bill_label)
        lay.addWidget(self.diary_label); lay.addStretch(1)

    def load(self, res: WriteResult, diary_path: Path, bill_path: Path) -> None:
        ok = res.bill_ok and res.diary_ok
        self.title_label.setText("写入成功" if ok else "没有全部写入，看下面的原因")
        self.title_label.setProperty("kind", "ok" if ok else "bad")
        self.title_label.style().unpolish(self.title_label)
        self.title_label.style().polish(self.title_label)
        if res.bill_ok:
            self.bill_label.setText(f"账单：已写入 {res.bill_rows} 行 → {bill_path}")
        else:
            self.bill_label.setText(f"账单：未写入 —— {res.bill_error}")
        if res.diary_ok:
            verb = "已替换当天记录" if res.diary_replaced else "已写入"
            self.diary_label.setText(f"日记：{verb} → {diary_path}")
        else:
            self.diary_label.setText(f"日记：写入失败 —— {res.diary_error}")
