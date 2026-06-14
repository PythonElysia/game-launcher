"""游戏详情区 — 选中游戏时的大封面 + 信息 + 启动按钮 + 工具区"""
import os
import subprocess

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout,
                                QLabel, QPushButton, QScrollArea, QFrame,
                                QMessageBox)
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QPixmap


class GameDetail(QScrollArea):
    """游戏详情视图，可滚动"""

    play_requested = Signal(str)   # 请求启动游戏，携带 game_id
    add_tool_clicked = Signal(str) # 请求添加工具，携带 game_id
    remove_tool_requested = Signal(str, int)  # 删除工具，携带 game_id + index
    back_clicked = Signal()        # 点击返回按钮

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_game = None
        self.setWidgetResizable(True)
        self.setObjectName("detailArea")
        self._setup_ui()

    def _setup_ui(self):
        container = QWidget()
        self._layout = QVBoxLayout(container)
        self._layout.setContentsMargins(32, 24, 32, 24)
        self._layout.setSpacing(16)

        # 返回按钮
        back_btn = QPushButton("← 返回")
        back_btn.setObjectName("backBtn")
        back_btn.clicked.connect(self.back_clicked.emit)
        self._layout.addWidget(back_btn)

        # 封面横幅
        self.banner = QLabel()
        self.banner.setObjectName("bannerImage")
        self.banner.setAlignment(Qt.AlignCenter)
        self.banner.setFixedHeight(250)
        self._layout.addWidget(self.banner)

        # 游戏标题
        self.title_label = QLabel()
        self.title_label.setObjectName("gameTitle")
        self.title_label.setAlignment(Qt.AlignCenter)
        self._layout.addWidget(self.title_label)

        # 信息行：分类 + 游玩时间
        info_layout = QHBoxLayout()
        info_layout.setAlignment(Qt.AlignCenter)
        self.category_label = QLabel()
        self.category_label.setObjectName("infoLabel")
        info_layout.addWidget(self.category_label)
        info_layout.addWidget(QLabel("  "))
        self.played_label = QLabel()
        self.played_label.setObjectName("infoLabel")
        info_layout.addWidget(self.played_label)
        self._layout.addLayout(info_layout)

        # "开始游戏" 按钮（大）
        self.play_btn = QPushButton("  开始游戏")
        self.play_btn.setObjectName("playBtn")
        self.play_btn.clicked.connect(self._on_play_clicked)
        self._layout.addWidget(self.play_btn, alignment=Qt.AlignCenter)

        # 备注
        self.notes_label = QLabel()
        self.notes_label.setObjectName("notesLabel")
        self.notes_label.setWordWrap(True)
        self._layout.addWidget(self.notes_label)

        # 分隔线
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setObjectName("divider")
        self._layout.addWidget(line)

        # 工具区域
        tools_header = QHBoxLayout()
        tools_title = QLabel("  外部工具")
        tools_title.setObjectName("sectionTitle")
        tools_header.addWidget(tools_title)
        tools_header.addStretch()
        self.add_tool_btn = QPushButton("+ 添加工具")
        self.add_tool_btn.setObjectName("secondaryBtn")
        self.add_tool_btn.clicked.connect(self._on_add_tool)
        tools_header.addWidget(self.add_tool_btn)
        self._layout.addLayout(tools_header)

        # 工具按钮容器
        self.tools_container = QHBoxLayout()
        self.tools_container.setSpacing(8)
        self._layout.addLayout(self.tools_container)

        self._layout.addStretch()
        self.setWidget(container)

    # ========== 公共接口 ==========

    def show_game(self, game: dict, cover_manager):
        """显示游戏详情"""
        self._current_game = game

        # 横幅（优先 banner，回退 cover）
        banner_path = cover_manager.get_banner_path(game["id"])
        if banner_path and os.path.exists(banner_path):
            pixmap = QPixmap(banner_path)
            if not pixmap.isNull():
                scaled = pixmap.scaledToWidth(460, Qt.SmoothTransformation)
                # 限制最大高度为 250，超出则等比缩小
                if scaled.height() > 250:
                    scaled = scaled.scaled(460, 250, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self.banner.setPixmap(scaled)
            else:
                self.banner.setText("暂无横幅")
        else:
            self.banner.setText("暂无横幅")

        # 标题
        self.title_label.setText(game.get("name", ""))

        # 分类
        cat = game.get("category", "未分类")
        self.category_label.setText(f"  {cat}  ")

        # 游玩时间
        last = game.get("last_played", "")
        if last:
            self.played_label.setText(f"  最近游玩: {last[:10]}  ")
        else:
            self.played_label.setText("  从未游玩  ")

        # 备注
        notes = game.get("notes", "")
        if notes:
            self.notes_label.setText(f"备注：{notes}")
        else:
            self.notes_label.setText("")

        # 工具
        self._refresh_tools(game.get("tools", []))

        self.setVisible(True)

    def clear(self):
        """清空详情"""
        self._current_game = None
        self.banner.clear()
        self.title_label.clear()
        self.category_label.clear()
        self.played_label.clear()
        self.notes_label.clear()
        self._clear_tools()
        self.setVisible(False)

    # ========== 内部逻辑 ==========

    def _refresh_tools(self, tools: list):
        """刷新工具按钮列表"""
        self._clear_tools()
        for i, tool in enumerate(tools):
            row = QHBoxLayout()
            btn = QPushButton(f"  {tool['name']}  ")
            btn.setObjectName("toolBtn")
            btn.clicked.connect(lambda checked, p=tool["exe_path"]: self._launch_tool(p))
            row.addWidget(btn)

            del_btn = QPushButton("X")
            del_btn.setObjectName("toolDelBtn")
            del_btn.setFixedSize(24, 24)
            del_btn.clicked.connect(lambda checked, idx=i: self._on_remove_tool(idx))
            row.addWidget(del_btn)

            self.tools_container.addLayout(row)

    def _clear_tools(self):
        """清除工具按钮"""
        while self.tools_container.count():
            item = self.tools_container.takeAt(0)
            self._clear_layout(item)

    def _clear_layout(self, item):
        """递归清除布局中的 widget"""
        if item.layout():
            while item.layout().count():
                child = item.layout().takeAt(0)
                self._clear_layout(child)
            item.layout().deleteLater()
        elif item.widget():
            item.widget().deleteLater()

    def _on_play_clicked(self):
        """启动游戏"""
        if not self._current_game:
            return
        exe_path = self._current_game.get("exe_path", "")
        if not os.path.exists(exe_path):
            QMessageBox.warning(self, "错误",
                                f"游戏文件不存在：\n{exe_path}")
            return
        try:
            subprocess.Popen([exe_path], shell=True)
            self.play_requested.emit(self._current_game["id"])
        except Exception as e:
            QMessageBox.warning(self, "错误", f"启动失败：\n{str(e)}")

    def _launch_tool(self, exe_path: str):
        """启动外部工具"""
        if not os.path.exists(exe_path):
            QMessageBox.warning(self, "错误", f"工具文件不存在：\n{exe_path}")
            return
        try:
            subprocess.Popen([exe_path], shell=True)
        except Exception as e:
            QMessageBox.warning(self, "错误", f"启动工具失败：\n{str(e)}")

    def _on_add_tool(self):
        """发出添加工具信号"""
        if self._current_game:
            self.add_tool_clicked.emit(self._current_game["id"])

    def _on_remove_tool(self, index: int):
        """发出删除工具信号"""
        if self._current_game:
            self.remove_tool_requested.emit(self._current_game["id"], index)
