from datetime import date

from diary_app.models import DayEntry, Expense, fmt_amount


def make_day(**kw):
    return DayEntry(
        day=kw.get("day", date(2026, 9, 21)),
        meals=kw.get("meals", {"lunch": ("", 13.0), "dinner": ("麻辣烫", 13.0)}),
        shower=kw.get("shower", True),
        others=kw.get("others", [Expense("打车", 10.0, "机场")]),
        learned=kw.get("learned", ""),
        plan=kw.get("plan", ""),
    )


def test_fmt_amount():
    assert fmt_amount(13.0) == "13"
    assert fmt_amount(2.3) == "2.3"
    assert fmt_amount(4.65) == "4.65"


def test_bill_items_order_and_names():
    items = make_day().bill_items()
    assert [(i.name, i.amount) for i in items] == [
        ("午餐", 13.0), ("晚餐-麻辣烫", 13.0), ("洗澡", 2.0), ("喝水", 1.0), ("打车", 10.0),
    ]


def test_zero_or_missing_meal_excluded():
    day = make_day(meals={"breakfast": ("", 0.0), "supper": ("", -3.0)})
    names = [i.name for i in day.bill_items()]
    assert "早饭" not in names and "夜宵" not in names


def test_meal_without_desc_plain_name():
    day = make_day(meals={"lunch": ("", 13.0)}, shower=False, others=[])
    assert [(i.name, i.amount) for i in day.bill_items()] == [("午餐", 13.0), ("喝水", 1.0)]
