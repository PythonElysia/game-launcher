"""图片裁剪对话框 — 支持锁定宽高比，鼠标拖拽选区"""
import os
import tempfile
from PIL import Image

from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                                QPushButton, QMessageBox)
from PySide6.QtCore import Qt, QRectF, QPointF, Signal
from PySide6.QtGui import (QPixmap, QPainter, QPen, QColor, QBrush,
                            QMouseEvent, QPaintEvent, QCursor)


class _CropCanvas(QLabel):
    """裁剪画布 — 显示图片 + 拖拽选区 + 锁定宽高比"""

    crop_confirmed = Signal()

    def __init__(self, source_path: str, aspect_ratio: float = 0.0, parent=None):
        super().__init__(parent)
        self._source_path = source_path
        self._aspect_ratio = aspect_ratio  # 0 = 自由比例

        # 加载并缩放原图以适应画布
        self._source_pixmap = QPixmap(source_path)
        if self._source_pixmap.isNull():
            raise ValueError(f"无法加载图片: {source_path}")

        self.setMinimumSize(400, 300)
        self.setMouseTracking(True)
        self.setCursor(Qt.CrossCursor)

        # 内部状态
        self._display_pixmap = None     # 缩放后的显示用 pixmap
        self._scale = 1.0               # 原图/显示图 比例
        self._offset_x = 0              # 显示图在控件中的 X 偏移
        self._offset_y = 0              # 显示图在控件中的 Y 偏移
        self._selection = None          # QRectF，控件坐标系中的选区
        self._drag_mode = ""            # 'new' | 'move' | 'resize_tl' | 'resize_tr' | 'resize_bl' | 'resize_br'
        self._drag_origin = QPointF()   # 拖拽起始鼠标位置
        self._drag_saved_rect = QRectF()# 拖拽开始时的选区
        self._handle_size = 8           # 角手柄大小

    # ========== 公共接口 ==========

    def get_source_crop_rect(self) -> tuple:
        """将控件坐标选区映射回原图像素坐标，返回 (left, top, right, bottom)"""
        if self._selection is None or self._selection.isEmpty():
            return None
        r = self._selection
        left   = max(0, int((r.left()   - self._offset_x) * self._scale))
        top    = max(0, int((r.top()    - self._offset_y) * self._scale))
        right  = min(self._source_pixmap.width(),  int((r.right()  - self._offset_x) * self._scale))
        bottom = min(self._source_pixmap.height(), int((r.bottom() - self._offset_y) * self._scale))
        if left >= right or top >= bottom:
            return None
        return (left, top, right, bottom)

    # ========== 缩放与布局 ==========

    def resizeEvent(self, event):
        """控件大小变化时重新缩放显示图"""
        super().resizeEvent(event)
        self._update_display()

    def _update_display(self):
        """缩放原图以适应控件尺寸，保持宽高比"""
        cw = self.width()
        ch = self.height()
        if cw < 10 or ch < 10:
            return

        pw = self._source_pixmap.width()
        ph = self._source_pixmap.height()
        self._scale = max(pw / cw, ph / ch)  # 填满策略：选较大的那个缩放比

        dw = int(pw / self._scale)
        dh = int(ph / self._scale)
        self._display_pixmap = self._source_pixmap.scaled(
            dw, dh, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self._offset_x = (cw - dw) // 2
        self._offset_y = (ch - dh) // 2

    # ========== 绘制 ==========

    def paintEvent(self, event: QPaintEvent):
        painter = QPainter(self)

        # 1. 绘制显示图
        if self._display_pixmap and not self._display_pixmap.isNull():
            painter.drawPixmap(int(self._offset_x), int(self._offset_y),
                               self._display_pixmap)
        else:
            painter.fillRect(self.rect(), QColor(30, 30, 30))

        # 2. 半透明遮罩
        if self._selection and not self._selection.isEmpty():
            overlay = QColor(0, 0, 0, 140)
            painter.setBrush(QBrush(overlay))
            painter.setPen(Qt.NoPen)
            # 四个遮罩区域（选区周围）
            r = self._selection
            # 上
            painter.drawRect(QRectF(0, 0, self.width(), r.top()))
            # 下
            painter.drawRect(QRectF(0, r.bottom(), self.width(), self.height() - r.bottom()))
            # 左
            painter.drawRect(QRectF(0, r.top(), r.left(), r.height()))
            # 右
            painter.drawRect(QRectF(r.right(), r.top(), self.width() - r.right(), r.height()))

            # 3. 选区边框（虚线）
            pen = QPen(QColor("#6c9cff"), 2, Qt.DashLine)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawRect(r)

            # 4. 四角手柄
            handle_color = QColor("#6c9cff")
            painter.setBrush(QBrush(handle_color))
            painter.setPen(Qt.NoPen)
            hs = self._handle_size
            corners = [
                QRectF(r.left() - hs/2, r.top() - hs/2, hs, hs),
                QRectF(r.right() - hs/2, r.top() - hs/2, hs, hs),
                QRectF(r.left() - hs/2, r.bottom() - hs/2, hs, hs),
                QRectF(r.right() - hs/2, r.bottom() - hs/2, hs, hs),
            ]
            for cr in corners:
                painter.drawRect(cr)

        painter.end()

    # ========== 鼠标交互 ==========

    def _get_handle_at(self, pos: QPointF) -> str:
        """检测鼠标是否在某个角手柄上，返回 '' | 'tl' | 'tr' | 'bl' | 'br'"""
        if self._selection is None:
            return ''
        hs = self._handle_size + 4  # 稍大一点的命中区域
        r = self._selection
        corners = {
            'tl': QPointF(r.left(), r.top()),
            'tr': QPointF(r.right(), r.top()),
            'bl': QPointF(r.left(), r.bottom()),
            'br': QPointF(r.right(), r.bottom()),
        }
        for key, cp in corners.items():
            if abs(pos.x() - cp.x()) < hs and abs(pos.y() - cp.y()) < hs:
                return key
        return ''

    def mousePressEvent(self, event: QMouseEvent):
        pos = event.pos()
        pt = QPointF(pos.x(), pos.y())

        if event.button() == Qt.LeftButton:
            handle = self._get_handle_at(pt)
            if handle:
                # 从角拖拽缩放
                self._drag_mode = "resize_" + handle
                self._drag_origin = pt
                self._drag_saved_rect = QRectF(self._selection)
                self.setCursor(self._cursor_for_handle(handle))
            elif self._selection and self._selection.contains(pt):
                # 移动选区
                self._drag_mode = "move"
                self._drag_origin = pt
                self._drag_saved_rect = QRectF(self._selection)
                self.setCursor(Qt.ClosedHandCursor)
            else:
                # 开始新选区
                self._drag_mode = "new"
                self._drag_origin = pt
                self._selection = None
                self.setCursor(Qt.CrossCursor)

        self.update()

    def mouseMoveEvent(self, event: QMouseEvent):
        pt = QPointF(event.pos().x(), event.pos().y())

        if self._drag_mode == "new":
            self._update_new_selection(pt)
        elif self._drag_mode == "move":
            self._update_move_selection(pt)
        elif self._drag_mode.startswith("resize_"):
            self._update_resize_selection(pt)
        else:
            # 没有在拖拽，更新光标
            handle = self._get_handle_at(pt)
            if handle:
                self.setCursor(self._cursor_for_handle(handle))
            elif self._selection and self._selection.contains(pt):
                self.setCursor(Qt.OpenHandCursor)
            else:
                self.setCursor(Qt.CrossCursor)

        self.update()

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self._drag_mode = ""
            self.setCursor(Qt.CrossCursor if not (self._selection and self._selection.contains(
                QPointF(event.pos().x(), event.pos().y()))) else Qt.OpenHandCursor)
        self.update()

    def _update_new_selection(self, pt: QPointF):
        """拖出新选区，应用宽高比锁定"""
        x1, y1 = self._drag_origin.x(), self._drag_origin.y()
        x2, y2 = pt.x(), pt.y()

        # 限制在图片范围内
        x1 = max(self._offset_x, min(x1, self._offset_x + self._display_pixmap.width()))
        y1 = max(self._offset_y, min(y1, self._offset_y + self._display_pixmap.height()))
        x2 = max(self._offset_x, min(x2, self._offset_x + self._display_pixmap.width()))
        y2 = max(self._offset_y, min(y2, self._offset_y + self._display_pixmap.height()))

        if self._aspect_ratio > 0:
            dx = x2 - x1
            dy = y2 - y1
            # 根据主导方向确定宽高
            if abs(dx) / max(abs(dy), 0.01) > self._aspect_ratio:
                # 宽度主导，按比例求高度
                sign_y = 1 if dy >= 0 else -1
                h = abs(dx) / self._aspect_ratio
                x2 = x1 + dx
                y2 = y1 + h * sign_y
            else:
                # 高度主导，按比例求宽度
                sign_x = 1 if dx >= 0 else -1
                w = abs(dy) * self._aspect_ratio
                x2 = x1 + w * sign_x
                y2 = y1 + dy

        self._selection = QRectF(
            min(x1, x2), min(y1, y2),
            abs(x2 - x1), abs(y2 - y1)
        )

    def _update_move_selection(self, pt: QPointF):
        """移动选区"""
        dx = pt.x() - self._drag_origin.x()
        dy = pt.y() - self._drag_origin.y()
        r = QRectF(self._drag_saved_rect)
        r.translate(dx, dy)

        # 限制在图片范围内
        img_left = self._offset_x
        img_top = self._offset_y
        img_right = self._offset_x + self._display_pixmap.width()
        img_bottom = self._offset_y + self._display_pixmap.height()

        if r.left() < img_left:
            r.translate(img_left - r.left(), 0)
        if r.top() < img_top:
            r.translate(0, img_top - r.top())
        if r.right() > img_right:
            r.translate(img_right - r.right(), 0)
        if r.bottom() > img_bottom:
            r.translate(0, img_bottom - r.bottom())

        self._selection = r

    def _update_resize_selection(self, pt: QPointF):
        """从角缩放选区，保持宽高比"""
        saved = self._drag_saved_rect
        handle = self._drag_mode.replace("resize_", "")

        if handle == "br":
            fixed = saved.topLeft()
            moving = pt
        elif handle == "bl":
            fixed = saved.topRight()
            moving = QPointF(pt.x(), pt.y())
        elif handle == "tr":
            fixed = saved.bottomLeft()
            moving = QPointF(pt.x(), pt.y())
        elif handle == "tl":
            fixed = saved.bottomRight()
            moving = pt

        # 限制在图片区域内
        img_left = self._offset_x
        img_top = self._offset_y
        img_right = self._offset_x + self._display_pixmap.width()
        img_bottom = self._offset_y + self._display_pixmap.height()
        moving.setX(max(img_left, min(moving.x(), img_right)))
        moving.setY(max(img_top, min(moving.y(), img_bottom)))

        if self._aspect_ratio > 0:
            dx = moving.x() - fixed.x()
            dy = moving.y() - fixed.y()
            if abs(dx) / max(abs(dy), 0.01) > self._aspect_ratio:
                sign_y = 1 if dy >= 0 else -1
                moving.setY(fixed.y() + abs(dx) / self._aspect_ratio * sign_y)
            else:
                sign_x = 1 if dx >= 0 else -1
                moving.setX(fixed.x() + abs(dy) * self._aspect_ratio * sign_x)

        self._selection = QRectF(
            min(fixed.x(), moving.x()), min(fixed.y(), moving.y()),
            abs(moving.x() - fixed.x()), abs(moving.y() - fixed.y())
        )

    def _cursor_for_handle(self, handle: str) -> QCursor:
        cursors = {
            'tl': Qt.SizeFDiagCursor,
            'br': Qt.SizeFDiagCursor,
            'tr': Qt.SizeBDiagCursor,
            'bl': Qt.SizeBDiagCursor,
        }
        return QCursor(cursors.get(handle, Qt.CrossCursor))


class CropDialog(QDialog):
    """图片裁剪对话框 — 通用，可锁定宽高比并指定输出尺寸"""

    def __init__(self, source_path: str, aspect_ratio: float = 0.0,
                 output_size: tuple = None, parent=None):
        super().__init__(parent)
        self._source_path = source_path
        self._aspect_ratio = aspect_ratio
        self._output_size = output_size
        self._cropped_path = ""

        self.setWindowTitle("裁剪图片")
        self.resize(720, 540)
        self.setMinimumSize(480, 360)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # 比例提示
        if self._aspect_ratio > 0:
            # 用分数近似显示
            hint = f"裁剪比例 — {self._aspect_ratio:.2f}:1（拖拽选区锁定比例）"
        else:
            hint = "自由比例（拖拽任意选区）"
        hint_label = QLabel(hint)
        hint_label.setStyleSheet("color: #969696; font-size: 13px; padding: 4px 0;")
        layout.addWidget(hint_label)

        # 裁剪画布
        try:
            self._canvas = _CropCanvas(self._source_path, self._aspect_ratio, self)
        except ValueError as e:
            QMessageBox.warning(self, "错误", str(e))
            self.reject()
            return
        layout.addWidget(self._canvas, stretch=1)

        # 底部按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        cancel_btn = QPushButton("取消")
        cancel_btn.setObjectName("secondaryBtn")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        confirm_btn = QPushButton("确认裁剪")
        confirm_btn.setObjectName("primaryBtn")
        confirm_btn.clicked.connect(self._do_crop)
        btn_layout.addWidget(confirm_btn)

        layout.addLayout(btn_layout)

    def _do_crop(self):
        """执行裁剪"""
        rect = self._canvas.get_source_crop_rect()
        if rect is None:
            QMessageBox.warning(self, "提示", "请先在图片上拖拽一个裁剪选区")
            return

        left, top, right, bottom = rect
        try:
            img = Image.open(self._source_path)
            cropped = img.crop((left, top, right, bottom))

            if self._output_size:
                cropped = cropped.resize(self._output_size, Image.LANCZOS)

            if cropped.mode != "RGB":
                cropped = cropped.convert("RGB")

            fd, tmp_path = tempfile.mkstemp(suffix=".png", prefix="crop_")
            os.close(fd)
            cropped.save(tmp_path, "PNG")
            self._cropped_path = tmp_path
            self.accept()
        except Exception as e:
            QMessageBox.warning(self, "错误", f"裁剪失败：{str(e)}")

    def get_cropped_path(self) -> str:
        """获取裁剪后的临时 PNG 文件路径（exec() == Accepted 后调用）"""
        return self._cropped_path
