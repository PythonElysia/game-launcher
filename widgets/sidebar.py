"""侧边栏 — 搜索框 + 游戏列表 + 分类折叠 + 操作按钮"""
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QLineEdit,
                                QListWidget, QListWidgetItem, QPushButton,
                                QHBoxLayout)
from PySide6.QtCore import Signal, Qt

from widgets.category_bar import CategoryBar


class Sidebar(QWidget):
    """左侧边栏：搜索、游戏列表、分类、添加/设置按钮"""

    game_selected = Signal(str)       # 选中游戏，携带 game_id
    game_right_clicked = Signal(str)  # 右键游戏，携带 game_id
    add_game_clicked = Signal()
    settings_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setMinimumWidth(200)
        self.setMaximumWidth(400)
        self._current_category = "全部"
        self._all_games = []
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # === 搜索框 ===
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索游戏...")
        self.search_input.setObjectName("searchBox")
        self.search_input.textChanged.connect(self._apply_filter)
        layout.addWidget(self.search_input)

        # === 游戏列表 ===
        self.game_list = QListWidget()
        self.game_list.setObjectName("gameList")
        self.game_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.game_list.customContextMenuRequested.connect(self._on_context_menu)
        self.game_list.currentRowChanged.connect(self._on_selection_changed)
        self.game_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        layout.addWidget(self.game_list, stretch=1)

        # === 分类折叠栏 ===
        self.category_bar = CategoryBar()
        self.category_bar.category_selected.connect(self._on_category_selected)
        layout.addWidget(self.category_bar)

        # === 底部按钮 ===
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(6)

        add_btn = QPushButton("+ 添加")
        add_btn.setObjectName("actionBtn")
        add_btn.clicked.connect(self.add_game_clicked.emit)
        btn_layout.addWidget(add_btn)

        settings_btn = QPushButton("设置")
        settings_btn.setObjectName("settingsBtn")
        settings_btn.clicked.connect(self.settings_clicked.emit)
        btn_layout.addWidget(settings_btn)

        layout.addLayout(btn_layout)

    # ========== 公共接口 ==========

    def refresh(self, games: list, categories: list, category_counts: dict):
        """刷新全部数据：游戏列表 + 分类统计"""
        self._all_games = games
        self.category_bar.refresh(categories, category_counts)
        self._apply_filter()

    def select_game(self, game_id: str):
        """程序化选中某个游戏（用于外部设置选中项）"""
        for i in range(self.game_list.count()):
            item = self.game_list.item(i)
            if item.data(Qt.UserRole) == game_id:
                self.game_list.setCurrentRow(i)
                return

    # ========== 内部逻辑 ==========

    def _apply_filter(self):
        """按分类 + 搜索词过滤游戏列表"""
        query = self.search_input.text().lower()
        self.game_list.clear()

        for game in self._all_games:
            # 分类过滤
            if self._current_category != "全部" and game.get("category") != self._current_category:
                continue
            # 搜索过滤
            if query and query not in game["name"].lower() and query not in game.get("notes", "").lower():
                continue
            self._add_game_item(game)

    def _add_game_item(self, game: dict):
        """向列表中添加一个游戏项"""
        item = QListWidgetItem()
        item.setData(Qt.UserRole, game["id"])
        cat = game.get("category", "")
        display = f"  {game['name']}"
        if cat:
            display += f"  [{cat}]"
        item.setText(display)
        self.game_list.addItem(item)

    def _on_selection_changed(self, row: int):
        if row >= 0:
            item = self.game_list.item(row)
            game_id = item.data(Qt.UserRole)
            self.game_selected.emit(game_id)

    def _on_category_selected(self, category: str):
        self._current_category = category
        self._apply_filter()

    def _on_context_menu(self, pos):
        """右键菜单"""
        item = self.game_list.itemAt(pos)
        if item:
            game_id = item.data(Qt.UserRole)
            self.game_right_clicked.emit(game_id)
