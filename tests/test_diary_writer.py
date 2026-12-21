from datetime import date

from diary_app.diary_writer import SEP_LINE, append_or_replace, render_day
from tests.test_models import make_day


def test_render_basic():
    text = render_day(make_day())
    assert "2026年9月21日 星期一" in text
    assert "【早餐】无" in text
    assert "【午餐】13元" in text
    assert "【晚餐】麻辣烫 13元" in text
    assert "【夜宵】无" in text
    assert "【其他消费】打车 10" in text
    assert "【自动记录】喝水 1；洗澡 2" in text
    assert "今天学了什么 / 做了什么：\n（略）" in text
    assert "明天打算：\n（略）" in text


def test_render_no_shower_and_empty_others():
    day = make_day(shower=False, others=[], meals={"lunch": ("", 13.0)},
                   learned="学了 COM", plan="写代码")
    text = render_day(day)
    assert "【其他消费】无" in text
    assert "洗澡" not in text.split("【自动记录】")[1]
    assert "学了 COM" in text and "写代码" in text


def test_append_new_file(tmp_path):
    p = tmp_path / "日记.txt"
    assert append_or_replace(p, render_day(make_day())) is False   # 新文件 = 追加
    text = p.read_text(encoding="utf-8")
    assert text.count(SEP_LINE) == 2  # 每段首尾各一条


def test_same_day_replaced_not_duplicated(tmp_path):
    p = tmp_path / "日记.txt"
    append_or_replace(p, render_day(make_day()))
    assert append_or_replace(p, render_day(make_day(learned="第二次"))) is True  # 同日 = 替换
    text = p.read_text(encoding="utf-8")
    assert text.count(SEP_LINE) == 2
    assert text.count("第二次") == 1


def test_two_days_appended(tmp_path):
    p = tmp_path / "日记.txt"
    append_or_replace(p, render_day(make_day(day=date(2026, 9, 20))))
    assert append_or_replace(p, render_day(make_day(day=date(2026, 9, 21)))) is False  # 不同日 = 追加
    text = p.read_text(encoding="utf-8")
    assert text.count(SEP_LINE) == 4
    assert "2026年9月20日" in text and "2026年9月21日" in text
