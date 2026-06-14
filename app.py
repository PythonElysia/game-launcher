"""主窗口 — 组装侧边栏和内容区"""
import os
from PySide6.QtWidgets import (QMainWindow, QSplitter, QLabel, QStackedWidget,
                                QWidget, QVBoxLayout, QScrollArea, QGridLayout,
                                QMenu)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon, QPainter, QPixmap

from data_manager import DataManager
from cover_manager import CoverManager
from widgets.sidebar import Sidebar
from widgets.game_detail import GameDetail
from widgets.game_card import GameCard
from widgets.dialogs import GameDialog, ToolDialog, confirm_delete
from widgets.settings_panel import SettingsPanel


class _BgWidget(QWidget):
    """带背景图的容器 — 用 QPainter 绘制，比 QSS background-image 更可靠"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._bg_pixmap = None

    def set_bg_image(self, path: str):
        """设置背景图片，path 为空则清除"""
        if path and os.path.exists(path):
            self._bg_pixmap = QPixmap(path)
        else:
            self._bg_pixmap = None
        self.update()

    def paintEvent(self, event):
        """绘制背景图（缩放填满 + 居中裁切）"""
        if self._bg_pixmap and not self._bg_pixmap.isNull():
            painter = QPainter(self)
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            # 等比缩放填满控件
            scaled = self._bg_pixmap.scaled(
                self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            x = (self.width() - scaled.width()) // 2
            y = (self.height() - scaled.height()) // 2
            painter.drawPixmap(x, y, scaled)
            painter.end()
        # 不调用 super()，避免默认背景色覆盖


class MainWindow(QMainWindow):
    """游戏启动器主窗口，Steam 风格布局"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("游戏启动器")
        self.resize(1200, 800)
        self.setMinimumSize(900, 600)

        self.data_manager = DataManager()
        self.cover_manager = CoverManager()
        self._current_game_id = None

        self._setup_ui()
        self._connect_signals()
        self._refresh()

    def _setup_ui(self):
        """构建主界面"""
        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(1)

        # === 左侧栏 ===
        self.sidebar = Sidebar()

        # === 右侧内容区（背景容器 + 页面栈） ===
        self.bg_widget = _BgWidget()
        self.bg_widget.setObjectName("contentArea")
        bg_layout = QVBoxLayout(self.bg_widget)
        bg_layout.setContentsMargins(0, 0, 0, 0)

        self.content_stack = QStackedWidget()
        self.content_stack.setObjectName("contentStack")
        self.content_stack.setStyleSheet("background: transparent;")
        bg_layout.addWidget(self.content_stack)

        # 页面 0：网格视图（未选中游戏时）
        self.grid_page = self._create_grid_page()
        self.content_stack.addWidget(self.grid_page)

        # 页面 1：游戏详情（选中游戏时）
        self.game_detail = GameDetail()
        self.content_stack.addWidget(self.game_detail)

        # 页面 2：设置面板
        self.settings_panel = SettingsPanel()
        self.content_stack.addWidget(self.settings_panel)

        # 默认显示网格
        self.content_stack.setCurrentIndex(0)

        splitter.addWidget(self.sidebar)
        splitter.addWidget(self.bg_widget)
        splitter.setSizes([260, 940])
        self.setCentralWidget(splitter)

        # 加载已保存的自定义样式
        customization = self.data_manager.get_setting("customization", {})
        self._apply_customization(customization)

    def _create_grid_page(self) -> QScrollArea:
        """创建卡片网格视图"""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setObjectName("gridPage")

        self.grid_widget = QWidget()
        self.grid_layout = QGridLayout(self.grid_widget)
        self.grid_layout.setContentsMargins(24, 24, 24, 24)
        self.grid_layout.setSpacing(16)
        self.grid_layout.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        scroll.setWidget(self.grid_widget)
        return scroll

    def _connect_signals(self):
        """连接信号和槽"""
        # 侧边栏
        self.sidebar.game_selected.connect(self._on_game_selected)
        self.sidebar.game_right_clicked.connect(self._on_right_click)
        self.sidebar.add_game_clicked.connect(self._on_add_game)
        self.sidebar.settings_clicked.connect(self._on_settings)

        # 游戏详情
        self.game_detail.play_requested.connect(self._on_play_game)
        self.game_detail.add_tool_clicked.connect(self._on_add_tool)
        self.game_detail.remove_tool_requested.connect(self._on_remove_tool)

        # 设置面板
        self.settings_panel.customization_changed.connect(self._on_customization_changed)
        self.settings_panel.back_clicked.connect(self._go_home)
        self.game_detail.back_clicked.connect(self._go_home)

    # ========== 刷新 ==========

    def _refresh(self):
        """刷新全部界面"""
        games = self.data_manager.get_all_games()
        categories = self.data_manager.get_categories()
        counts = self.data_manager.get_category_counts()
        self.sidebar.refresh(games, categories, counts)
        self._refresh_grid(games)

    def _refresh_grid(self, games: list):
        """刷新卡片网格"""
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not games:
            empty_label = QLabel("还没有添加任何游戏\n\n点击左侧 [+ 添加] 开始吧")
            empty_label.setObjectName("emptyHint")
            empty_label.setAlignment(Qt.AlignCenter)
            self.grid_layout.addWidget(empty_label, 0, 0)
            return

        sort_by = self.data_manager.get_setting("sort_by", "last_played")
        sorted_games = self.data_manager.sort_games(games, sort_by)

        cols = max(3, (self.content_stack.width() - 48) // 240)

        for i, game in enumerate(sorted_games):
            card = GameCard(game, self.cover_manager)
            card.clicked.connect(self._on_game_selected)
            card.play_clicked.connect(self._on_play_game)
            card.right_clicked.connect(self._on_right_click)
            self.grid_layout.addWidget(card, i // cols, i % cols)

    # ========== 信号处理 ==========

    def _on_game_selected(self, game_id: str):
        """选中游戏 → 显示详情页"""
        game = self.data_manager.get_game(game_id)
        if not game:
            return
        self._current_game_id = game_id
        self.game_detail.show_game(game, self.cover_manager)
        self.content_stack.setCurrentIndex(1)

    def _on_play_game(self, game_id: str):
        """启动游戏后记录时间并刷新"""
        self.data_manager.record_played(game_id)
        self._refresh()

    def _on_right_click(self, game_id: str):
        """右键菜单"""
        game = self.data_manager.get_game(game_id)
        if not game:
            return

        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #2a2a2a;
                border: 1px solid #3a3a3a;
                color: #e6e6e6;
                padding: 4px;
            }
            QMenu::item {
                padding: 8px 24px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background-color: #3a3a5a;
            }
        """)

        edit_action = menu.addAction("  编辑信息")
        delete_action = menu.addAction("  删除游戏")

        action = menu.exec(self.cursor().pos())

        if action == edit_action:
            self._on_edit_game(game_id)
        elif action == delete_action:
            self._on_delete_game(game_id)

    def _on_add_game(self):
        """弹出添加游戏对话框"""
        categories = self.data_manager.get_categories()
        dialog = GameDialog(self, categories=categories)
        if dialog.exec() == GameDialog.Accepted:
            data = dialog.get_data()
            game_id = self.data_manager.add_game(**data)
            if data["cover"] and data["cover"] != self.cover_manager.get_cover_path(game_id):
                self.cover_manager.save_cover(data["cover"], game_id)
            if data.get("banner"):
                self.cover_manager.save_banner(data["banner"], game_id)
            self._refresh()
            self.sidebar.select_game(game_id)

    def _on_edit_game(self, game_id: str):
        """弹出编辑游戏对话框"""
        game = self.data_manager.get_game(game_id)
        if not game:
            return
        categories = self.data_manager.get_categories()
        dialog = GameDialog(self, game=game, categories=categories)
        if dialog.exec() == GameDialog.Accepted:
            data = dialog.get_data()
            if data["cover"] and data["cover"] != game.get("cover"):
                new_path = self.cover_manager.save_cover(data["cover"], game_id)
                data["cover"] = new_path
            if data.get("banner") and data["banner"] != game.get("banner"):
                new_path = self.cover_manager.save_banner(data["banner"], game_id)
                data["banner"] = new_path
            self.data_manager.update_game(game_id, **data)
            self._refresh()
            self._refresh_detail(game_id)

    def _on_delete_game(self, game_id: str):
        """确认并删除游戏"""
        game = self.data_manager.get_game(game_id)
        if not game:
            return
        if confirm_delete(self, game["name"]):
            self.cover_manager.delete_cover(game_id)
            self.cover_manager.delete_banner(game_id)
            self.data_manager.delete_game(game_id)
            self._current_game_id = None
            self.game_detail.clear()
            self.content_stack.setCurrentIndex(0)
            self._refresh()

    def _on_add_tool(self, game_id: str):
        """弹出添加工具对话框"""
        dialog = ToolDialog(self)
        if dialog.exec() == ToolDialog.Accepted:
            data = dialog.get_data()
            self.data_manager.add_tool(game_id, **data)
            self._refresh_detail(game_id)

    def _on_remove_tool(self, game_id: str, index: int):
        """删除工具"""
        self.data_manager.remove_tool(game_id, index)
        self._refresh_detail(game_id)

    def _on_settings(self):
        """打开设置面板"""
        customization = self.data_manager.get_setting("customization", {})
        sort_by = self.data_manager.get_setting("sort_by", "last_played")
        self.settings_panel.set_data(customization, sort_by)
        self.content_stack.setCurrentIndex(2)

    def _on_customization_changed(self):
        """自定义设置变化 → 保存并应用"""
        data = self.settings_panel.get_data()
        sort_by = self.settings_panel.get_sort_by()

        # 保存图片到 resources/ 目录
        os.makedirs("resources", exist_ok=True)
        for key in ["app_icon", "background"]:
            src = data.get(key, "")
            if src and not src.startswith("resources/"):
                dst = f"resources/custom_{key}.png"
                try:
                    from PIL import Image
                    img = Image.open(src)
                    if img.mode != "RGB":
                        img = img.convert("RGB")
                    img.save(dst)
                    data[key] = dst
                    self.settings_panel._image_paths[key] = dst
                except Exception:
                    pass

        # 保存设置
        self.data_manager.set_setting("customization", data)
        self.data_manager.set_setting("sort_by", sort_by)

        # 应用自定义
        self._apply_customization(data)

    def _apply_customization(self, customization: dict):
        """应用自定义设置到界面（空设置时应用默认样式）"""
        if not customization:
            customization = {}

        # 应用图标
        icon_path = customization.get("app_icon", "")
        if icon_path and os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        # 强调色样式表
        accent = customization.get("accent_color", "#6c9cff")
        self.setStyleSheet(self._build_stylesheet(accent))

        # 背景壁纸 — 直接设置到 _BgWidget，走 QPainter 绘制
        bg_path = customization.get("background", "")
        self.bg_widget.set_bg_image(bg_path)

        # 背景图存在时让子页面透明以露出背景
        has_bg = bool(bg_path and os.path.exists(bg_path))
        self.grid_page.setStyleSheet(
            "background: transparent; border: none;" if has_bg
            else "background-color: #1b1b1b; border: none;"
        )
        self.game_detail.setStyleSheet(
            "background: transparent;" if has_bg
            else "background-color: #1b1b1b; border: none;"
        )

        # 刷新网格
        self._rebuild_grid()

    def _refresh_detail(self, game_id: str):
        """刷新当前详情页"""
        game = self.data_manager.get_game(game_id)
        if game:
            self.game_detail.show_game(game, self.cover_manager)

    def resizeEvent(self, event):
        """窗口大小变化时重建卡片网格"""
        super().resizeEvent(event)
        if hasattr(self, 'grid_layout'):
            QTimer.singleShot(50, self._rebuild_grid)

    def _go_home(self):
        """返回卡片网格首页"""
        self._current_game_id = None
        self.game_detail.clear()
        self.content_stack.setCurrentIndex(0)

    def _rebuild_grid(self):
        """无损重建网格（保持游戏数据不变）"""
        games = self.data_manager.get_all_games()
        self._refresh_grid(games)

    # ========== 样式表 ==========

    def _build_stylesheet(self, accent: str = "#6c9cff") -> str:
        """动态构建样式表，支持自定义强调色"""
        accent_hover = self._lighten_color(accent)

        sheet = """
            #sidebar { background-color: #171717; }
            #contentArea { background-color: #1b1b1b; }
            #contentStack { background: transparent; }

            /* 搜索框 */
            #searchBox {
                background-color: #2a2a2a; border: 1px solid #3a3a3a;
                border-radius: 6px; padding: 8px 12px;
                color: #e6e6e6; font-size: 14px;
            }
            #searchBox:focus { border-color: __ACCENT__; }

            /* 游戏列表 */
            #gameList {
                background-color: transparent; border: none;
                color: #e6e6e6; font-size: 14px; outline: none;
            }
            #gameList::item {
                padding: 8px 12px; border-left: 3px solid transparent;
            }
            #gameList::item:selected {
                background-color: #2a3a5a; border-left: 3px solid __ACCENT__;
            }
            #gameList::item:hover { background-color: #252525; }

            /* 分类 */
            #sectionTitle {
                color: #969696; font-size: 11px; font-weight: bold; padding: 4px 0;
            }
            #divider { color: #2a2a2a; }
            #categoryBtn {
                background-color: transparent; border: none; border-radius: 4px;
                text-align: left; padding: 6px 12px; color: #969696; font-size: 13px;
            }
            #categoryBtn:hover { color: #e6e6e6; background-color: #252525; }
            #categoryBtn:checked { color: __ACCENT__; }

            /* 按钮 */
            #actionBtn, #settingsBtn {
                background-color: #2a2a2a; border: 1px solid #3a3a3a;
                border-radius: 6px; padding: 8px 16px;
                color: #e6e6e6; font-size: 13px;
            }
            #actionBtn:hover, #settingsBtn:hover { border-color: __ACCENT__; }

            /* 返回按钮 */
            #backBtn {
                background-color: transparent; border: none;
                color: __ACCENT__; font-size: 14px;
                padding: 4px 0;
            }
            #backBtn:hover { color: __ACCENT_HOVER__; }

            /* 游戏卡片 */
            #gameCard {
                background-color: #2a2a2a; border: 1px solid #333;
                border-radius: 8px;
            }
            #gameCard:hover {
                background-color: #303040; border-color: __ACCENT__;
                margin-top: -4px;
            }
            #cardCover {
                background-color: #1b1b1b; border-radius: 4px;
                color: #969696; font-size: 13px;
            }
            #cardName {
                color: #e6e6e6; font-size: 14px; font-weight: bold;
            }
            #cardCategory {
                color: __ACCENT__; font-size: 12px;
                background-color: #1b1b1b; border-radius: 4px;
                padding: 2px 8px;
            }
            #cardTime {
                color: #969696; font-size: 11px;
            }
            #cardPlayBtn {
                background-color: #1b1b1b; border: 1px solid #3a3a3a;
                border-radius: 4px; padding: 6px; color: #e6e6e6;
                font-size: 13px;
            }
            #cardPlayBtn:hover {
                background-color: __ACCENT__; border-color: __ACCENT__; color: white;
            }

            /* 详情区 */
            #detailArea { background-color: #1b1b1b; border: none; }
            #bannerImage {
                background-color: #2a2a2a; border-radius: 8px;
                color: #969696; font-size: 16px;
            }
            #gameTitle {
                color: #e6e6e6; font-size: 28px; font-weight: bold;
            }
            #infoLabel {
                color: #969696; font-size: 13px;
                background-color: #2a2a2a; border-radius: 4px;
                padding: 4px 12px;
            }
            #playBtn {
                background-color: __ACCENT__; color: white; border: none;
                border-radius: 8px; padding: 16px 48px;
                font-size: 20px; font-weight: bold;
            }
            #playBtn:hover { background-color: __ACCENT_HOVER__; }
            #notesLabel {
                color: #969696; font-size: 13px; padding: 12px;
                background-color: #222; border-radius: 6px;
            }
            #secondaryBtn {
                background-color: transparent; border: 1px solid #3a3a3a;
                border-radius: 6px; padding: 6px 14px;
                color: #969696; font-size: 13px;
            }
            #secondaryBtn:hover { border-color: __ACCENT__; color: #e6e6e6; }
            #toolBtn {
                background-color: #2a2a2a; border: 1px solid #3a3a3a;
                border-radius: 6px; padding: 8px 16px;
                color: #e6e6e6; font-size: 13px;
            }
            #toolBtn:hover { border-color: __ACCENT__; }
            #toolDelBtn {
                background-color: transparent; border: none;
                color: #666; font-size: 12px; font-weight: bold;
            }
            #toolDelBtn:hover { color: #ff4444; }

            /* 空状态 */
            #emptyHint {
                color: #666; font-size: 18px; padding: 100px;
            }

            /* 滚动条 */
            QScrollBar:vertical {
                background: #1b1b1b; width: 8px;
            }
            QScrollBar::handle:vertical {
                background: #3a3a3a; border-radius: 4px; min-height: 30px;
            }
            QScrollBar::handle:vertical:hover { background: #4a4a4a; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }

            /* 弹窗 */
            QDialog {
                background-color: #1e1e1e;
            }
            QDialog QLabel {
                color: #e6e6e6; font-size: 13px;
            }
            #dialogInput, #dialogCombo, #dialogTextEdit {
                background-color: #2a2a2a; border: 1px solid #3a3a3a;
                border-radius: 6px; padding: 8px 12px;
                color: #e6e6e6; font-size: 14px;
            }
            #dialogInput:focus, #dialogTextEdit:focus {
                border-color: __ACCENT__;
            }
            #dialogCombo {
                padding: 8px 12px;
            }
            #dialogCombo QAbstractItemView {
                background-color: #2a2a2a; border: 1px solid #3a3a3a;
                color: #e6e6e6; selection-background-color: #3a3a5a;
            }
            #dialogCoverLabel {
                color: #969696; font-size: 13px;
            }
            #dialogBrowse {
                background-color: #2a2a2a; border: 1px solid #3a3a3a;
                border-radius: 6px; padding: 8px 14px;
                color: #e6e6e6; font-size: 13px;
            }
            #dialogBrowse:hover { border-color: __ACCENT__; }
            #primaryBtn {
                background-color: __ACCENT__; color: white; border: none;
                border-radius: 6px; padding: 8px 24px;
                font-size: 14px; font-weight: bold;
            }
            #primaryBtn:hover { background-color: __ACCENT_HOVER__; }
        """

        sheet = sheet.replace("__ACCENT__", accent)
        sheet = sheet.replace("__ACCENT_HOVER__", accent_hover)
        return sheet

    @staticmethod
    def _lighten_color(hex_color: str) -> str:
        """将十六进制颜色变亮一些（用于 hover 效果）"""
        c = hex_color.lstrip("#")
        r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
        r = min(255, r + 30)
        g = min(255, g + 30)
        b = min(255, b + 30)
        return f"#{r:02x}{g:02x}{b:02x}"
