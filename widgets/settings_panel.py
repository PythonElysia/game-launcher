"""设置面板 — 排序 + UI 自定义（图标/壁纸/卡片/强调色）"""
import os
import shutil

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                                QPushButton, QComboBox, QFrame, QScrollArea,
                                QFileDialog, QColorDialog, QMessageBox)
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QPixmap, QColor


class SettingsPanel(QScrollArea):
    """设置页面，可滚动"""

    customization_changed = Signal()  # 自定义变化时通知主窗口刷新
    back_clicked = Signal()          # 点击返回按钮

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setObjectName("settingsPage")
        self._setup_ui()

    def _setup_ui(self):
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(48, 32, 48, 32)
        layout.setSpacing(24)

        # 返回按钮
        back_btn = QPushButton("← 返回")
        back_btn.setObjectName("backBtn")
        back_btn.clicked.connect(self.back_clicked.emit)
        layout.addWidget(back_btn)

        # 标题
        title = QLabel("设置")
        title.setObjectName("settingsTitle")
        layout.addWidget(title)

        # ===== 排序设置 =====
        layout.addWidget(self._section_title("排序方式"))
        self.sort_combo = QComboBox()
        self.sort_combo.setObjectName("dialogCombo")
        self.sort_combo.addItem("最近游玩", "last_played")
        self.sort_combo.addItem("名称 A-Z", "name")
        self.sort_combo.addItem("最近添加", "added_date")
        layout.addWidget(self.sort_combo)

        # ===== 强调色 =====
        layout.addWidget(self._section_title("强调色"))
        color_row = QHBoxLayout()
        color_row.setSpacing(12)
        self.color_preview = QLabel()
        self.color_preview.setFixedSize(40, 40)
        self.color_preview.setObjectName("colorPreview")
        color_row.addWidget(self.color_preview)
        self.color_btn = QPushButton("选择颜色...")
        self.color_btn.setObjectName("secondaryBtn")
        self.color_btn.clicked.connect(self._pick_color)
        color_row.addWidget(self.color_btn)
        color_row.addStretch()
        layout.addLayout(color_row)

        # ===== 应用图标 =====
        layout.addWidget(self._section_title("应用图标"))
        self._add_image_row(layout, "app_icon", "选择图标图片...")

        # ===== 背景壁纸 =====
        layout.addWidget(self._section_title("背景壁纸"))
        self._add_image_row(layout, "background", "选择背景图片...")

        layout.addStretch()
        self.setWidget(container)

        # 存储图片路径引用
        self._image_paths = {"app_icon": "", "background": ""}
        self._accent_color = "#6c9cff"

    def _section_title(self, text: str) -> QLabel:
        """创建小节标题"""
        label = QLabel(text)
        label.setObjectName("settingsSectionTitle")
        return label

    def _add_image_row(self, parent_layout, key: str, btn_text: str):
        """添加一行图片选择控件"""
        row = QHBoxLayout()
        row.setSpacing(8)

        preview = QLabel()
        preview.setObjectName(f"{key}Preview")
        preview.setFixedSize(120, 80)
        preview.setAlignment(Qt.AlignCenter)
        preview.setStyleSheet("background-color: #2a2a2a; border-radius: 6px; color: #666; font-size: 12px;")
        preview.setText("未设置")

        info = QLabel("未设置")
        info.setObjectName("imgInfo")

        btn = QPushButton(btn_text)
        btn.setObjectName("secondaryBtn")
        btn.clicked.connect(lambda checked, k=key, p=preview, i=info: self._browse_image(k, p, i))

        crop_btn = QPushButton("裁剪")
        crop_btn.setObjectName("secondaryBtn")
        crop_btn.clicked.connect(lambda checked, k=key, p=preview, i=info: self._crop_image(k, p, i))

        clear_btn = QPushButton("清除")
        clear_btn.setObjectName("secondaryBtn")
        clear_btn.clicked.connect(lambda checked, k=key, p=preview, i=info: self._clear_image(k, p, i))

        row.addWidget(preview)
        row.addWidget(info, stretch=1)
        row.addWidget(btn)
        row.addWidget(crop_btn)
        row.addWidget(clear_btn)
        parent_layout.addLayout(row)

        # 缓存预览控件引用
        setattr(self, f"_preview_{key}", preview)
        setattr(self, f"_info_{key}", info)

    def _browse_image(self, key: str, preview: QLabel, info: QLabel):
        """浏览选择图片"""
        path, _ = QFileDialog.getOpenFileName(
            self, "选择图片", "",
            "图片文件 (*.png *.jpg *.jpeg *.bmp *.ico);;所有文件 (*.*)"
        )
        if path:
            self._image_paths[key] = path
            pixmap = QPixmap(path)
            if not pixmap.isNull():
                preview.setPixmap(pixmap.scaled(120, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                preview.setStyleSheet("background-color: transparent; border-radius: 6px;")
                name = path.replace("\\", "/").split("/")[-1]
                info.setText(name)
                self.customization_changed.emit()

    def _clear_image(self, key: str, preview: QLabel, info: QLabel):
        """清除已选图片"""
        self._image_paths[key] = ""
        preview.setPixmap(QPixmap())
        preview.setStyleSheet("background-color: #2a2a2a; border-radius: 6px; color: #666; font-size: 12px;")
        preview.setText("未设置")
        info.setText("未设置")
        self.customization_changed.emit()

    def _crop_image(self, key: str, preview: QLabel, info: QLabel):
        """裁剪已选图片"""
        src = self._image_paths.get(key, "")
        if not src or not os.path.exists(src):
            QMessageBox.warning(self, "提示", "请先选择图片")
            return

        # 根据类型确定裁剪参数
        if key == "app_icon":
            aspect = 1.0        # 方形
            out_size = (256, 256)
        else:  # background
            aspect = 0.0        # 自由比例
            out_size = None     # 保持原始分辨率

        from widgets.crop_dialog import CropDialog
        dlg = CropDialog(src, aspect_ratio=aspect, output_size=out_size, parent=self)
        if dlg.exec() == CropDialog.Accepted:
            self._image_paths[key] = dlg.get_cropped_path()
            pixmap = QPixmap(self._image_paths[key])
            if not pixmap.isNull():
                preview.setPixmap(pixmap.scaled(120, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                preview.setStyleSheet("background-color: transparent; border-radius: 6px;")
                name = self._image_paths[key].replace("\\", "/").split("/")[-1]
                info.setText(f"已裁剪: {name}")
                self.customization_changed.emit()

    def _pick_color(self):
        """选择强调色"""
        color = QColorDialog.getColor(QColor(self._accent_color), self, "选择强调色")
        if color.isValid():
            self._accent_color = color.name()
            self.color_preview.setStyleSheet(
                f"background-color: {self._accent_color}; border-radius: 8px;"
            )
            self.customization_changed.emit()

    # ===== 公共接口 =====

    def set_data(self, customization: dict, sort_by: str):
        """从数据加载设置"""
        # 排序
        idx = self.sort_combo.findData(sort_by)
        if idx >= 0:
            self.sort_combo.setCurrentIndex(idx)

        if not customization:
            return

        # 强调色
        self._accent_color = customization.get("accent_color", "#6c9cff")
        self.color_preview.setStyleSheet(
            f"background-color: {self._accent_color}; border-radius: 8px;"
        )

        # 图片
        for key in ["app_icon", "background"]:
            path = customization.get(key, "")
            if path and os.path.exists(path):
                self._image_paths[key] = path
                preview = getattr(self, f"_preview_{key}")
                info = getattr(self, f"_info_{key}")
                pixmap = QPixmap(path)
                if not pixmap.isNull():
                    preview.setPixmap(pixmap.scaled(120, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                    preview.setStyleSheet("background-color: transparent; border-radius: 6px;")
                    name = path.replace("\\", "/").split("/")[-1]
                    info.setText(name)

    def get_data(self) -> dict:
        """返回当前自定义设置"""
        return {
            "app_icon": self._image_paths.get("app_icon", ""),
            "background": self._image_paths.get("background", ""),
            "accent_color": self._accent_color,
        }

    def get_sort_by(self) -> str:
        """返回当前排序方式"""
        return self.sort_combo.currentData()
