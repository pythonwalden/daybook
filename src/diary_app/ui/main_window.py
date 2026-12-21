from __future__ import annotations

from datetime import date
from pathlib import Path

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (QApplication, QDateEdit, QFileDialog, QHBoxLayout,
                               QLabel, QMessageBox, QPushButton, QStackedWidget,
                               QVBoxLayout, QWidget)

from .. import config
from ..controller import WriteController
from ..models import DayEntry
from .pages import ConfirmPage, MealRow, OthersPage, ResultPage, ShowerPage, TextPage

MEAL_KEYS = ("breakfast", "lunch", "dinner", "supper")
MEAL_LABELS = ("早饭", "午餐", "晚餐", "夜宵")
NEXT_TEXT = {0: "下一题", 1: "下一题", 2: "下一题", 3: "下一题", 4: "去确认", 5: "写日记", 6: "退出"}


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("写日记")
        self.resize(720, 560)
        self.bill_path = Path(config.load_config()["bill_path"])
        self.controller = WriteController(self.bill_path, config.diary_path_of(self.bill_path))

        root = QVBoxLayout(self)
        title = QLabel("写日记"); title.setObjectName("titleLabel")
        root.addWidget(title)
        top = QHBoxLayout()
        top.addWidget(QLabel("日期（默认今天，可改日期补写）："))
        self.date_edit = QDateEdit(); self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setMaximumDate(QDate.currentDate())
        top.addWidget(self.date_edit); top.addStretch(1)
        root.addLayout(top)

        self.stack = QStackedWidget(); root.addWidget(self.stack, 1)
        self.meals_page = QWidget()
        meals_lay = QVBoxLayout(self.meals_page)
        self.meal_rows = {k: MealRow(lb) for k, lb in zip(MEAL_KEYS, MEAL_LABELS)}
        for r in self.meal_rows.values():
            meals_lay.addWidget(r)
        meals_lay.addStretch(1)
        self.shower_page = ShowerPage()
        self.others_page = OthersPage()
        self.learned_page = TextPage("今天学了什么 / 做了什么？（可跳过）", "写点什么都行……")
        self.plan_page = TextPage("明天打算做什么？（可跳过）", "写点什么都行……")
        self.confirm_page = ConfirmPage()
        self.result_page = ResultPage()
        for p in (self.meals_page, self.shower_page, self.others_page, self.learned_page,
                  self.plan_page, self.confirm_page, self.result_page):
            self.stack.addWidget(p)

        nav = QHBoxLayout()
        self.back_btn = QPushButton("上一步"); self.back_btn.setObjectName("secondaryBtn")
        self.next_btn = QPushButton("下一题")
        nav.addWidget(self.back_btn); nav.addStretch(1); nav.addWidget(self.next_btn)
        root.addLayout(nav)

        self.back_btn.clicked.connect(self._go_back)
        self.next_btn.clicked.connect(self._go_next)
        self.shower_page.answered.connect(
            lambda: self._go_next() if self.stack.currentIndex() == 1 else None)
        self._sync_nav()

    # ---- 导航 ----
    def _go_next(self) -> None:
        i = self.stack.currentIndex()
        if i == 5:
            self._on_write(); return
        if i == 6:
            self.close(); return
        if i == 4:
            self.confirm_page.load(self.collect_day())
        self.stack.setCurrentIndex(i + 1); self._sync_nav()

    def _go_back(self) -> None:
        i = self.stack.currentIndex()
        if i > 0:
            self.stack.setCurrentIndex(i - 1); self._sync_nav()

    def _sync_nav(self) -> None:
        i = self.stack.currentIndex()
        self.back_btn.setVisible(i not in (0, 6))
        self.next_btn.setText(NEXT_TEXT[i])

    # ---- 数据 ----
    def selected_date(self) -> date:
        q = self.date_edit.date()
        return date(q.year(), q.month(), q.day())

    def collect_day(self) -> DayEntry:
        return DayEntry(
            day=self.selected_date(),
            meals={k: row.value() for k, row in self.meal_rows.items()},
            shower=self.shower_page.answer(),
            others=self.others_page.expenses(),
            learned=self.learned_page.text(),
            plan=self.plan_page.text(),
        )

    def _validation_errors(self) -> list[str]:
        errors = []
        if any(row.has_error() for row in self.meal_rows.values()):
            errors.append("三餐金额必须是大于 0 的数字")
        if self.others_page.bad_rows():
            errors.append("其他消费：项目名和金额（大于 0 的数字）都要填好，或删掉空行")
        return errors

    # ---- 执行 ----
    def _on_write(self) -> None:
        errors = self._validation_errors()
        if errors:
            QMessageBox.warning(self, "还有要改的", "\n".join(errors))
            return
        day = self.collect_day()
        self.next_btn.setEnabled(False)
        self.next_btn.setText("写入中…")
        QApplication.processEvents()          # 让按钮状态先刷新出来
        try:
            res = self.controller.run(day, confirm_insert=self._confirm_insert)
            if res.missing_file:
                new_path, _ = QFileDialog.getOpenFileName(
                    self, "找不到账单表，请选择账单表文件",
                    str(self.bill_path.parent), "表格 (*.xls *.xlsx)")
                if not new_path:
                    QMessageBox.information(self, "未写入", "没有选择账单表，本次未写入。")
                    return
                self.bill_path = Path(new_path)
                config.save_config({"bill_path": new_path})
                self.controller = WriteController(self.bill_path, config.diary_path_of(self.bill_path))
                res = self.controller.run(day, confirm_insert=self._confirm_insert)
        finally:
            self.next_btn.setEnabled(True)
            self.next_btn.setText(NEXT_TEXT[self.stack.currentIndex()])
        self.result_page.load(res, config.diary_path_of(self.bill_path), self.bill_path)
        self.stack.setCurrentIndex(6); self._sync_nav()

    def _confirm_insert(self, insert_row: int, count: int) -> bool:
        d = self.selected_date()
        ret = QMessageBox.question(
            self, "补写历史日期",
            f"账单表里没有 {d.year}年{d.month}月{d.day}日 的记录。\n"
            f"将按日期顺序在其正确位置插入 {count} 行，插入位置之后的内容会整体下移（不会覆盖），是否继续？")
        return ret == QMessageBox.StandardButton.Yes
