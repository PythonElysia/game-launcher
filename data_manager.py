"""数据管理器 — 负责 game_data.json 的读写操作"""
import json
import os
import shutil
import uuid
from datetime import datetime
from typing import Optional


class DataManager:
    """游戏数据管理，所有 JSON 操作通过此类进行"""

    def __init__(self, data_path: str = "game_data.json"):
        self.data_path = data_path
        self.data = self._load()

    def _load(self) -> dict:
        """加载数据文件，不存在则返回默认结构"""
        if not os.path.exists(self.data_path):
            return self._default_data()
        try:
            with open(self.data_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, IOError):
            backup = self.data_path + ".bak"
            if os.path.exists(backup):
                shutil.copy(backup, self.data_path)
                return self._load()
            return self._default_data()
        # Schema 迁移：确保所有游戏有 banner 字段
        for game in data.get("games", []):
            if "banner" not in game:
                game["banner"] = ""
        return data

    def _default_data(self) -> dict:
        """返回默认数据结构"""
        return {
            "categories": ["RPG", "射击", "休闲", "MOBA", "策略"],
            "games": [],
            "settings": {"sort_by": "last_played"}
        }

    def _save(self):
        """保存数据到文件，保存前先备份"""
        if os.path.exists(self.data_path):
            shutil.copy(self.data_path, self.data_path + ".bak")
        with open(self.data_path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    # ========== 游戏 CRUD ==========

    def get_all_games(self) -> list:
        """获取所有游戏列表"""
        return self.data["games"]

    def get_game(self, game_id: str) -> Optional[dict]:
        """根据 ID 获取单个游戏"""
        for game in self.data["games"]:
            if game["id"] == game_id:
                return game
        return None

    def add_game(self, name: str, exe_path: str, category: str = "",
                 cover: str = "", banner: str = "", notes: str = "") -> str:
        """添加游戏，返回新游戏的 id"""
        game_id = uuid.uuid4().hex[:12]
        now = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
        game = {
            "id": game_id,
            "name": name,
            "exe_path": exe_path,
            "category": category,
            "cover": cover,
            "banner": banner,
            "notes": notes,
            "last_played": "",
            "added_date": now,
            "tools": []
        }
        self.data["games"].append(game)

        if category and category not in self.data["categories"]:
            self.data["categories"].append(category)

        self._save()
        return game_id

    def update_game(self, game_id: str, **kwargs) -> bool:
        """更新游戏信息，传入需要修改的字段"""
        game = self.get_game(game_id)
        if not game:
            return False
        for key in ("name", "exe_path", "category", "cover", "banner", "notes"):
            if key in kwargs:
                game[key] = kwargs[key]
        if "category" in kwargs and kwargs["category"] not in self.data["categories"]:
            self.data["categories"].append(kwargs["category"])
        self._save()
        return True

    def delete_game(self, game_id: str) -> Optional[dict]:
        """删除游戏，返回被删除的游戏数据（供封面清理用）"""
        game = self.get_game(game_id)
        if not game:
            return None
        self.data["games"].remove(game)
        self._save()
        return game

    def record_played(self, game_id: str):
        """记录游戏启动时间"""
        game = self.get_game(game_id)
        if game:
            game["last_played"] = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
            self._save()

    # ========== 工具管理 ==========

    def add_tool(self, game_id: str, name: str, exe_path: str) -> bool:
        """为游戏添加外部工具"""
        game = self.get_game(game_id)
        if not game:
            return False
        game["tools"].append({"name": name, "exe_path": exe_path})
        self._save()
        return True

    def remove_tool(self, game_id: str, tool_index: int) -> bool:
        """删除游戏的某个工具（按索引）"""
        game = self.get_game(game_id)
        if not game or tool_index < 0 or tool_index >= len(game["tools"]):
            return False
        game["tools"].pop(tool_index)
        self._save()
        return True

    # ========== 分类管理 ==========

    def get_categories(self) -> list:
        """获取所有分类列表"""
        return self.data["categories"]

    def add_category(self, name: str):
        """添加新分类"""
        if name and name not in self.data["categories"]:
            self.data["categories"].append(name)
            self._save()

    def remove_category(self, name: str):
        """删除分类"""
        if name in self.data["categories"]:
            self.data["categories"].remove(name)
            self._save()

    def get_category_counts(self) -> dict:
        """返回每个分类下的游戏数量"""
        counts = {}
        for cat in self.data["categories"]:
            counts[cat] = len([g for g in self.data["games"] if g["category"] == cat])
        return counts

    # ========== 搜索与排序 ==========

    def search_games(self, query: str) -> list:
        """按名称和备注搜索游戏"""
        if not query:
            return self.data["games"]
        q = query.lower()
        return [g for g in self.data["games"]
                if q in g["name"].lower() or q in g.get("notes", "").lower()]

    def sort_games(self, games: list, sort_by: str = "last_played") -> list:
        """对游戏列表排序，返回新列表"""
        if sort_by == "name":
            return sorted(games, key=lambda g: g["name"].lower())
        elif sort_by == "added_date":
            return sorted(games, key=lambda g: g.get("added_date", ""), reverse=True)
        else:  # last_played（默认）
            return sorted(games, key=lambda g: g.get("last_played", ""), reverse=True)

    # ========== 设置 ==========

    def get_setting(self, key: str, default=None):
        """获取设置项"""
        return self.data["settings"].get(key, default)

    def set_setting(self, key: str, value):
        """修改设置项"""
        self.data["settings"][key] = value
        self._save()
