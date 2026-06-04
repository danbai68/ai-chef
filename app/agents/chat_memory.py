import sqlite3
import json
from datetime import datetime
import os


class ChatMemory:
    """SQLite 对话记忆管理"""

    def __init__(self, db_path: str = "resources/chat_memory.db"):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._init_table()

    def _init_table(self):
        """初始化表结构"""
        cursor = self.conn.cursor()
        cursor.execute("""
                       CREATE TABLE IF NOT EXISTS conversations
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY
                           AUTOINCREMENT,
                           session_id
                           TEXT
                           NOT
                           NULL,
                           role
                           TEXT
                           NOT
                           NULL, -- 'user' 或 'assistant'
                           content
                           TEXT
                           NOT
                           NULL,
                           image_url
                           TEXT, -- 可选的图片URL
                           timestamp
                           DATETIME
                           DEFAULT
                           CURRENT_TIMESTAMP
                       )
                       """)
        self.conn.commit()

    def add_message(self, session_id: str, role: str, content: str, image_url: str = None):
        """添加一条消息"""
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO conversations (session_id, role, content, image_url) VALUES (?, ?, ?, ?)",
            (session_id, role, content, image_url)
        )
        self.conn.commit()

    def get_history(self, session_id: str, limit: int = 10) -> list:
        """获取最近 N 条对话历史"""
        cursor = self.conn.cursor()
        cursor.execute(
            """SELECT role, content, image_url, timestamp
               FROM conversations
               WHERE session_id = ?
               ORDER BY timestamp DESC LIMIT ?""",
            (session_id, limit)
        )
        rows = cursor.fetchall()
        # 反转顺序（从早到晚）
        rows.reverse()

        history = []
        for role, content, image_url, timestamp in rows:
            history.append({
                "role": role,
                "content": content,
                "image_url": image_url,
                "time": timestamp
            })
        return history

    def clear_history(self, session_id: str):
        """清空某个会话的历史"""
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM conversations WHERE session_id = ?", (session_id,))
        self.conn.commit()


# 全局实例
chat_memory = ChatMemory()