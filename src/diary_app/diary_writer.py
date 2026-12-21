from __future__ import annotations

import re
from pathlib import Path

from .models import DIARY_LABELS, MEAL_KEYS, SHOWER_FEE, WATER_FEE, DayEntry, fmt_amount

SEP_LINE = "=" * 40
WEEKDAYS = ("星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日")


def render_day(d: DayEntry) -> str:
    lines = [
        SEP_LINE,
        f"{d.day.year}年{d.day.month}月{d.day.day}日 {WEEKDAYS[d.day.weekday()]}",
        SEP_LINE,
    ]
    for key in MEAL_KEYS:
        desc, amount = d.meals.get(key, ("", None))
        if amount is not None and amount > 0:
            body = f"{desc} {fmt_amount(amount)}元" if desc else f"{fmt_amount(amount)}元"
        else:
            body = "无"
        lines.append(f"【{DIARY_LABELS[key]}】{body}")
    lines.append("【其他消费】" + ("；".join(f"{e.name} {fmt_amount(e.amount)}" for e in d.others) if d.others else "无"))
    auto = f"喝水 {fmt_amount(WATER_FEE)}"
    if d.shower:
        auto += f"；洗澡 {fmt_amount(SHOWER_FEE)}"
    lines.append(f"【自动记录】{auto}")
    lines += ["", "今天学了什么 / 做了什么：", d.learned if d.learned else "（略）",
              "", "明天打算：", d.plan if d.plan else "（略）"]
    return "\n".join(lines)


def _split_blocks(text: str) -> list[list[str]]:
    """按「分隔符行 + 紧随的日期行」识别段起点（段尾也有分隔符，不能当起点）。"""
    lines = text.splitlines()
    starts = [i for i, ln in enumerate(lines)
              if ln.strip() == SEP_LINE and i + 1 < len(lines)
              and re.match(r"^\d{4}年", lines[i + 1].strip())]
    return [lines[s:(starts[j + 1] if j + 1 < len(starts) else len(lines))]
            for j, s in enumerate(starts)]


def append_or_replace(path: Path, rendered: str) -> bool:
    """写入日记；同日已存在时整体替换。返回是否发生了替换。"""
    date_line = rendered.splitlines()[1].strip()
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    blocks = _split_blocks(old)
    new_lines = rendered.splitlines()
    for i, b in enumerate(blocks):
        if len(b) > 1 and b[1].strip() == date_line:
            blocks[i] = new_lines  # 同一天：整体替换
            replaced = True
            break
    else:
        blocks.append(new_lines)
        replaced = False
    body = "\n\n".join("\n".join(b).rstrip("\n") for b in blocks)
    path.write_text(body + "\n", encoding="utf-8")
    return replaced
