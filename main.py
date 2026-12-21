import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))  # 开发态运行；打包后由 PyInstaller 解析

from PySide6.QtWidgets import QApplication

from diary_app import config
from diary_app.error_log import install_excepthook
from diary_app.ui.main_window import MainWindow
from diary_app.ui.styles import STYLE


def main() -> None:
    install_excepthook(config.CONFIG_PATH.parent / "error.txt")
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
