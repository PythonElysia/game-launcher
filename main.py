"""游戏启动器 — 程序入口"""
import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPalette, QColor


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("游戏启动器")

    # 深色主题调色板
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(27, 27, 27))
    palette.setColor(QPalette.WindowText, QColor(230, 230, 230))
    palette.setColor(QPalette.Base, QColor(42, 42, 42))
    palette.setColor(QPalette.Text, QColor(230, 230, 230))
    palette.setColor(QPalette.Button, QColor(42, 42, 42))
    palette.setColor(QPalette.ButtonText, QColor(230, 230, 230))
    palette.setColor(QPalette.Highlight, QColor(108, 156, 255))
    app.setPalette(palette)

    from app import MainWindow
    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
