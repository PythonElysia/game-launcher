"""弹窗集合 — 添加/编辑游戏、添加工具、确认删除"""
import os
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout,
                                QLabel, QLineEdit, QComboBox, QPushButton,
                                QTextEdit, QFileDialog, QMessageBox)
from PySide6.QtCore import Qt


class GameDialog(QDialog):
    """添加/编辑游戏弹窗 — 支持卡片封面和详情横幅分别上传"""

    def __init__(self, parent=None, game: dict = None, categories: list = None):
        super().__init__(parent)
        self.game = game
        self.categories = categories or []
        self.cover_path = game.get("cover", "") if game else ""
        self.banner_path = game.get("banner", "") if game else ""
        self._setup_ui()
        if game:
            self._fill_form(game)

    def _setup_ui(self):
        is_edit = self.game is not None
        self.setWindowTitle("编辑游戏" if is_edit else "添加游戏")
        self.setFixedSize(520, 660)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(24, 16, 24, 16)

        # 名称
        layout.addWidget(QLabel("游戏名称"))
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("输入游戏名称")
        self.name_input.setObjectName("dialogInput")
        layout.addWidget(self.name_input)

        # exe 路径
        layout.addWidget(QLabel("可执行文件路径"))
        path_row = QHBoxLayout()
        path_row.setSpacing(8)
        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText("选择游戏 .exe 文件")
        self.path_input.setObjectName("dialogInput")
        path_row.addWidget(self.path_input)
        browse_btn = QPushButton("浏览...")
        browse_btn.setObjectName("dialogBrowse")
        browse_btn.clicked.connect(self._browse_exe)
        path_row.addWidget(browse_btn)
        layout.addLayout(path_row)

        # 分类
        layout.addWidget(QLabel("分类"))
        self.category_combo = QComboBox()
        self.category_combo.setEditable(True)
        self.category_combo.setObjectName("dialogCombo")
        self.category_combo.addItems(self.categories)
        self.category_combo.setCurrentText("")
        self.category_combo.lineEdit().setPlaceholderText("选择或输入新分类")
        layout.addWidget(self.category_combo)

        # ---- 卡片封面 ----
        layout.addWidget(QLabel("卡片封面（可选，显示在网格卡片中）"))
        self._add_image_row(layout, "cover", "卡片封面")

        # ---- 详情横幅 ----
        layout.addWidget(QLabel("详情横幅（可选，显示在游戏详情页）"))
        self._add_image_row(layout, "banner", "详情横幅")

        # 备注
        layout.addWidget(QLabel("备注（可选）"))
        self.notes_input = QTextEdit()
        self.notes_input.setPlaceholderText("输入备注信息...")
        self.notes_input.setMaximumHeight(70)
        self.notes_input.setObjectName("dialogTextEdit")
        layout.addWidget(self.notes_input)

        # 按钮
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton("取消")
        cancel_btn.setObjectName("secondaryBtn")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)
        save_btn = QPushButton("保存")
        save_btn.setObjectName("primaryBtn")
        save_btn.clicked.connect(self._on_save)
        btn_row.addWidget(save_btn)
        layout.addLayout(btn_row)

    def _add_image_row(self, parent_layout, key: str, label: str):
        """添加一行图片选择 + 裁剪控件
        key: 'cover' 或 'banner'
        """
        row = QHBoxLayout()
        row.setSpacing(6)

        # 文件名标签
        name_label = QLabel("未选择")
        name_label.setObjectName("dialogCoverLabel")
        row.addWidget(name_label, stretch=1)

        # 选择按钮
        browse_btn = QPushButton("选择...")
        browse_btn.setObjectName("dialogBrowse")
        browse_btn.clicked.connect(
            lambda: self._browse_image(key, name_label))
        row.addWidget(browse_btn)

        # 裁剪按钮
        crop_btn = QPushButton("裁剪")
        crop_btn.setObjectName("secondaryBtn")
        crop_btn.clicked.connect(
            lambda: self._crop_image(key, name_label))
        row.addWidget(crop_btn)

        parent_layout.addLayout(row)

        # 缓存引用
        setattr(self, f"_{key}_label", name_label)

    # ========== 文件浏览 ==========

    def _browse_exe(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择可执行文件", "",
            "可执行文件 (*.exe);;所有文件 (*.*)"
        )
        if path:
            self.path_input.setText(path)

    def _browse_image(self, key: str, label: QLabel):
        """浏览选择图片（cover 或 banner）"""
        path, _ = QFileDialog.getOpenFileName(
            self, f"选择{key}图片", "",
            "图片文件 (*.png *.jpg *.jpeg *.bmp);;所有文件 (*.*)"
        )
        if path:
            if key == "cover":
                self.cover_path = path
            else:
                self.banner_path = path
            name = path.replace("\\", "/").split("/")[-1]
            label.setText(name)

    def _crop_image(self, key: str, label: QLabel):
        """裁剪已选图片"""
        src = self.cover_path if key == "cover" else self.banner_path
        if not src or not os.path.exists(src):
            QMessageBox.warning(self, "提示", f"请先选择图片再裁剪")
            return

        if key == "cover":
            aspect = 204.0 / 180.0     # 卡片宽高比
            out_size = (340, 300)
        else:
            aspect = 460.0 / 250.0     # 横幅宽高比
            out_size = (920, 500)

        from widgets.crop_dialog import CropDialog
        dlg = CropDialog(src, aspect_ratio=aspect, output_size=out_size, parent=self)
        if dlg.exec() == CropDialog.Accepted:
            cropped = dlg.get_cropped_path()
            if key == "cover":
                self.cover_path = cropped
            else:
                self.banner_path = cropped
            # 更新标签
            name = src.replace("\\", "/").split("/")[-1]
            label.setText(f"已裁剪: {name}")

    # ========== 表单填充 ==========

    def _fill_form(self, game: dict):
        """编辑模式下填充已有数据"""
        self.name_input.setText(game.get("name", ""))
        self.path_input.setText(game.get("exe_path", ""))
        cat = game.get("category", "")
        idx = self.category_combo.findText(cat)
        if idx >= 0:
            self.category_combo.setCurrentIndex(idx)
        elif cat:
            self.category_combo.setCurrentText(cat)
        self.notes_input.setPlainText(game.get("notes", ""))
        if game.get("cover"):
            self.cover_path = game["cover"]
            self._cover_label.setText("已设置封面")
        if game.get("banner"):
            self.banner_path = game["banner"]
            self._banner_label.setText("已设置横幅")

    # ========== 保存 ==========

    def _on_save(self):
        name = self.name_input.text().strip()
        exe = self.path_input.text().strip()
        if not name:
            QMessageBox.warning(self, "提示", "请输入游戏名称")
            return
        if not exe:
            QMessageBox.warning(self, "提示", "请选择游戏可执行文件")
            return
        self.accept()

    def get_data(self) -> dict:
        """返回表单数据"""
        return {
            "name": self.name_input.text().strip(),
            "exe_path": self.path_input.text().strip(),
            "category": self.category_combo.currentText().strip(),
            "cover": self.cover_path,
            "banner": self.banner_path,
            "notes": self.notes_input.toPlainText().strip()
        }


class ToolDialog(QDialog):
    """添加外部工具弹窗"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("添加外部工具")
        self.setFixedSize(450, 200)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(24, 20, 24, 20)

        layout.addWidget(QLabel("工具名称"))
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("例如：存档修改器")
        self.name_input.setObjectName("dialogInput")
        layout.addWidget(self.name_input)

        layout.addWidget(QLabel("可执行文件路径"))
        path_row = QHBoxLayout()
        path_row.setSpacing(8)
        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText("选择 .exe 文件")
        self.path_input.setObjectName("dialogInput")
        path_row.addWidget(self.path_input)
        browse_btn = QPushButton("浏览...")
        browse_btn.setObjectName("dialogBrowse")
        browse_btn.clicked.connect(self._browse)
        path_row.addWidget(browse_btn)
        layout.addLayout(path_row)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton("取消")
        cancel_btn.setObjectName("secondaryBtn")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)
        save_btn = QPushButton("添加")
        save_btn.setObjectName("primaryBtn")
        save_btn.clicked.connect(self._on_save)
        btn_row.addWidget(save_btn)
        layout.addLayout(btn_row)

    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择可执行文件", "",
            "可执行文件 (*.exe);;所有文件 (*.*)"
        )
        if path:
            self.path_input.setText(path)

    def _on_save(self):
        if not self.name_input.text().strip():
            QMessageBox.warning(self, "提示", "请输入工具名称")
            return
        if not self.path_input.text().strip():
            QMessageBox.warning(self, "提示", "请选择工具文件")
            return
        self.accept()

    def get_data(self) -> dict:
        return {
            "name": self.name_input.text().strip(),
            "exe_path": self.path_input.text().strip()
        }


def confirm_delete(parent, game_name: str) -> bool:
    """确认删除对话框"""
    result = QMessageBox.question(
        parent, "确认删除",
        f"确定要删除「{game_name}」吗？\n\n此操作不可恢复。",
        QMessageBox.Yes | QMessageBox.No,
        QMessageBox.No
    )
    return result == QMessageBox.Yes
