from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

MEAL_KEYS = ("breakfast", "lunch", "dinner", "supper")
MEAL_NAMES = {"breakfast": "早饭", "lunch": "午餐", "dinner": "晚餐", "supper": "夜宵"}
DIARY_LABELS = {"breakfast": "早餐", "lunch": "午餐", "dinner": "晚餐", "supper": "夜宵"}
SHOWER_FEE = 2.0
WATER_FEE = 1.0


def fmt_amount(v: float) -> str:
    """13.0 -> '13'，2.3 -> '2.3'"""
    return format(v, "g")


@dataclass
class Expense:
    name: str
    amount: float
    remark: str = ""


@dataclass
class DayEntry:
    day: date
    meals: dict[str, tuple[str, float | None]] = field(default_factory=dict)
    shower: bool = False
    others: list[Expense] = field(default_factory=list)
    learned: str = ""
    plan: str = ""

    def bill_items(self) -> list[Expense]:
        """问答结果 → 账单行（顺序：三餐、洗澡、喝水、其他消费）。只要产生消费就写入。"""
        items: list[Expense] = []
        for key in MEAL_KEYS:
            desc, amount = self.meals.get(key, ("", None))
            if amount is not None and amount > 0:
                name = MEAL_NAMES[key] + (f"-{desc}" if desc else "")
                items.append(Expense(name, float(amount)))
        if self.shower:
            items.append(Expense("洗澡", SHOWER_FEE))
        items.append(Expense("喝水", WATER_FEE))
        items.extend(self.others)
        return items
