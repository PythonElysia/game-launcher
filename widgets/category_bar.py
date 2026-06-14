"""分类折叠栏 — 显示分类列表及游戏数量"""
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QPushButton,
                                QLabel, QFrame)
from PySide6.QtCore import Signal


class CategoryBar(QWidget):
    """分类折叠栏，显示"全部"按钮和各分类按钮，标出游戏数量"""

    category_selected = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._buttons = {}
        self._setup_ui()

    def _setup_ui(self):
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(2)

        # 标题行
        title = QLabel("  分类")
        title.setObjectName("sectionTitle")
        self._layout.addWidget(title)

        # 分隔线
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setObjectName("divider")
        self._layout.addWidget(line)

        # 分类按钮容器
        self._btn_container = QVBoxLayout()
        self._btn_container.setSpacing(0)
        self._layout.addLayout(self._btn_container)
        self._layout.addStretch()

    def refresh(self, categories: list, counts: dict):
        """刷新分类按钮列表"""
        # 清除旧按钮
        for btn in self._buttons.values():
            self._btn_container.removeWidget(btn)
            btn.deleteLater()
        self._buttons.clear()

        # "全部"始终第一
        total = sum(counts.values())
        self._add_category_btn("全部", total, is_first=True)

        # 各分类
        for cat in categories:
            self._add_category_btn(cat, counts.get(cat, 0))

    def _add_category_btn(self, name: str, count: int, is_first: bool = False):
        """添加一个分类按钮"""
        btn = QPushButton(f"    {name} ({count})")
        btn.setObjectName("categoryBtn")
        btn.setCheckable(True)
        if is_first:
            btn.setChecked(True)
        btn.clicked.connect(lambda checked, n=name: self._on_click(n))
        self._btn_container.addWidget(btn)
        self._buttons[name] = btn

    def _on_click(self, name: str):
        """点击分类时切换选中状态并发出信号"""
        for n, btn in self._buttons.items():
            btn.setChecked(n == name)
        self.category_selected.emit(name)
