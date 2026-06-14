"""封面管理器 — 负责封面和横幅图片的存储、缩放、读取"""
import os
import shutil
from PIL import Image

# 卡片封面标准尺寸（宽高比 340:300 ≈ 204:180，匹配卡片显示比例）
COVER_WIDTH = 340
COVER_HEIGHT = 300

# 横幅标准尺寸（宽高比 920:500 ≈ 460:250，匹配详情显示比例）
BANNER_WIDTH = 920
BANNER_HEIGHT = 500

DEFAULT_COVER = "resources/default_cover.png"
DEFAULT_BANNER = "resources/default_banner.png"


class CoverManager:
    """封面文件管理，处理封面和横幅的保存、读取和清理"""

    def __init__(self, covers_dir: str = "covers"):
        self.covers_dir = covers_dir
        os.makedirs(covers_dir, exist_ok=True)

    # ========== 卡片封面 ==========

    def save_cover(self, source_path: str, game_id: str) -> str:
        """保存封面图到 covers/ 目录，自动缩放为 COVER_WIDTH×COVER_HEIGHT。
        返回封面图的相对路径。"""
        target_path = os.path.join(self.covers_dir, f"{game_id}.png")
        try:
            img = Image.open(source_path)
            img = img.resize((COVER_WIDTH, COVER_HEIGHT), Image.LANCZOS)
            if img.mode != "RGB":
                img = img.convert("RGB")
            img.save(target_path, "PNG")
            return target_path
        except Exception:
            if os.path.exists(DEFAULT_COVER):
                shutil.copy(DEFAULT_COVER, target_path)
            return target_path

    def get_cover_path(self, game_id: str) -> str:
        """获取封面图片路径。
        游戏有封面返回封面路径，没有则返回默认封面。"""
        path = os.path.join(self.covers_dir, f"{game_id}.png")
        if os.path.exists(path):
            return path
        if os.path.exists(DEFAULT_COVER):
            return DEFAULT_COVER
        return ""

    def delete_cover(self, game_id: str):
        """删除游戏的封面文件"""
        path = os.path.join(self.covers_dir, f"{game_id}.png")
        if os.path.exists(path):
            os.remove(path)

    # ========== 详情横幅 ==========

    def save_banner(self, source_path: str, game_id: str) -> str:
        """保存横幅图到 covers/ 目录，自动缩放为 BANNER_WIDTH×BANNER_HEIGHT。
        返回横幅图的相对路径。"""
        target_path = os.path.join(self.covers_dir, f"{game_id}_banner.png")
        try:
            img = Image.open(source_path)
            img = img.resize((BANNER_WIDTH, BANNER_HEIGHT), Image.LANCZOS)
            if img.mode != "RGB":
                img = img.convert("RGB")
            img.save(target_path, "PNG")
            return target_path
        except Exception:
            # 回退链：默认横幅 → 默认封面
            if os.path.exists(DEFAULT_BANNER):
                shutil.copy(DEFAULT_BANNER, target_path)
            elif os.path.exists(DEFAULT_COVER):
                shutil.copy(DEFAULT_COVER, target_path)
            return target_path

    def get_banner_path(self, game_id: str) -> str:
        """获取横幅图片路径。
        优先 banner → 回退 cover → 回退默认横幅 → 回退默认封面。"""
        path = os.path.join(self.covers_dir, f"{game_id}_banner.png")
        if os.path.exists(path):
            return path
        # 回退到封面
        cover = self.get_cover_path(game_id)
        if cover and cover != DEFAULT_COVER:
            return cover
        # 回退到默认
        if os.path.exists(DEFAULT_BANNER):
            return DEFAULT_BANNER
        if os.path.exists(DEFAULT_COVER):
            return DEFAULT_COVER
        return ""

    def delete_banner(self, game_id: str):
        """删除游戏的横幅文件"""
        path = os.path.join(self.covers_dir, f"{game_id}_banner.png")
        if os.path.exists(path):
            os.remove(path)
