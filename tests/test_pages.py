import pytest

from diary_app.models import Expense
from diary_app.ui.pages import ExpenseRow, MealRow, OthersPage


def test_meal_row_amount_validation(qtbot):
    w = MealRow("午餐")
    qtbot.addWidget(w)
    w.amount.setText("-3")
    assert w.value() == ("", None) and w.has_error()
    w.amount.setText("abc")
    assert w.has_error()
    w.amount.setText("13")
    assert w.value() == ("", 13.0) and not w.has_error()


def test_meal_row_rejects_nan_inf(qtbot):
    w = MealRow("午餐")
    qtbot.addWidget(w)
    for bad in ("nan", "inf", "-inf"):
        w.amount.setText(bad)
        assert w.value() == ("", None) and w.has_error(), bad


def test_meal_row_none_clears(qtbot):
    w = MealRow("夜宵")
    qtbot.addWidget(w)
    w.desc.setText("烧烤"); w.amount.setText("20")
    w.none_btn.setChecked(True)
    assert not w.desc.isEnabled() and not w.amount.isEnabled()
    assert w.value() == ("", None) and not w.has_error()


def test_meal_row_desc_returned(qtbot):
    w = MealRow("晚餐")
    qtbot.addWidget(w)
    w.desc.setText("麻辣烫"); w.amount.setText("13")
    assert w.value() == ("麻辣烫", 13.0)


def test_expense_row_states(qtbot):
    r = ExpenseRow("打车")
    qtbot.addWidget(r)
    assert r.is_active() and not r.is_valid()          # 只填了名
    r.amount.setText("10")
    assert r.is_valid()
    r.amount.setText("0")
    assert not r.is_valid()                             # 0 视为非法
    r.amount.setText("nan")
    assert not r.is_valid()                             # nan 视为非法
    r2 = ExpenseRow("咖啡"); r2.amount.setText("12"); r2.remark.setText("生椰")
    qtbot.addWidget(r2)
    assert r2.expense() == Expense("咖啡", 12.0, "生椰")


def test_others_page_quick_buttons(qtbot):
    p = OthersPage()
    qtbot.addWidget(p)
    p._add_row("咖啡"); p._rows[-1].amount.setText("12")
    p._add_row("打球"); p._rows[-1].amount.setText("9")
    p._add_row("")                                      # 空行不算错也不参与
    assert [e.name for e in p.expenses()] == ["咖啡", "打球"]
    assert p.bad_rows() == 0
    p._rows[0].amount.setText("x")
    assert p.bad_rows() == 1
