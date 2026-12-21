from __future__ import annotations

from PySide6.QtWidgets import QLineEdit

STYLE = """
QWidget { background: #FBF3E4; color: #5B4A3F; font-size: 15px; }
QLabel#titleLabel { font-size: 22px; font-weight: bold; color: #8C5A3A; }
QLineEdit, QPlainTextEdit, QDateEdit {
    background: #FFFDF7; border: 2px solid #E8D9BF; border-radius: 8px; padding: 6px 10px;
}
QLineEdit[error="true"] { border-color: #D9534F; background: #FFF4F3; }
QPushButton {
    background: #E8A87C; color: white; border: none; border-radius: 8px; padding: 8px 18px;
}
QPushButton:hover { background: #D97D54; }
QPushButton#secondaryBtn { background: #F0E3CB; color: #5B4A3F; }
QPushButton#choiceBtn:checked { background: #D97D54; color: white; }
QTableWidget, QHeaderView::section { background: #FFFDF7; border: 2px solid #E8D9BF; }
QCheckBox { spacing: 6px; }
QLabel#resultTitle { font-size: 24px; font-weight: bold; }
QLabel#resultTitle[kind="ok"] { color: #4E9A51; }
QLabel#resultTitle[kind="bad"] { color: #D9534F; }
"""


def mark_error(edit: QLineEdit, bad: bool) -> None:
    edit.setProperty("error", "true" if bad else "false")
    edit.style().unpolish(edit)
    edit.style().polish(edit)
