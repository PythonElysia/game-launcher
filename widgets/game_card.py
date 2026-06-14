"""游戏卡片 — 网格视图中的单个游戏卡片"""
from PySide6.QtWidgets import (QFrame, QVBoxLayout, QLabel,
                                QPushButton, QHBoxLayout)
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QPixmap
import os


class GameCard(QFrame):
    """游戏卡片，用于网格展示"""

    clicked = Signal(str)            # 点击卡片，携带 game_id
    play_clicked = Signal(str)       # 点击"开始游戏"，携带 game_id
    right_clicked = Signal(str)      # 右键卡片，携带 game_id

    def __init__(self, game: dict, cover_manager, parent=None):
        super().__init__(parent)
        self.game_id = game["id"]
        self.cover_manager = cover_manager
        self.setObjectName("gameCard")
        self.setFixedSize(220, 320)
        self.setCursor(Qt.PointingHandCursor)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(
            lambda pos: self.right_clicked.emit(self.game_id)
        )
        self._setup_ui(game)

    def _setup_ui(self, game: dict):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # 封面图
        cover_label = QLabel()
        cover_label.setObjectName("cardCover")
        cover_label.setFixedSize(204, 180)
        cover_label.setAlignment(Qt.AlignCenter)
        cover_label.setScaledContents(True)

        cover_path = self.cover_manager.get_cover_path(self.game_id)
        if cover_path and os.path.exists(cover_path):
            pixmap = QPixmap(cover_path)
            if not pixmap.isNull():
                cover_label.setPixmap(pixmap)
            else:
                cover_label.setText("暂无封面")
        else:
            cover_label.setText("暂无封面")
        layout.addWidget(cover_label, alignment=Qt.AlignCenter)

        # 游戏名
        name_label = QLabel(game.get("name", ""))
        name_label.setObjectName("cardName")
        name_label.setAlignment(Qt.AlignCenter)
        name_label.setWordWrap(False)
        layout.addWidget(name_label)

        # 分类标签
        cat = game.get("category", "")
        if cat:
            cat_label = QLabel(cat)
            cat_label.setObjectName("cardCategory")
            cat_label.setAlignment(Qt.AlignCenter)
            layout.addWidget(cat_label)

        layout.addStretch()

        # 最后游玩时间
        last = game.get("last_played", "")
        if last:
            time_label = QLabel(f"最近: {last[:10]}")
        else:
            time_label = QLabel("从未游玩")
        time_label.setObjectName("cardTime")
        time_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(time_label)

        # "开始游戏" 按钮
        play_btn = QPushButton("开始游戏")
        play_btn.setObjectName("cardPlayBtn")
        play_btn.clicked.connect(lambda: self.play_clicked.emit(self.game_id))
        layout.addWidget(play_btn)

    def mousePressEvent(self, event):
        """点击卡片触发"""
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.game_id)
        super().mousePressEvent(event)
