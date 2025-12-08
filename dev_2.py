"""
Модуль для работы с комментариями (уязвимая версия)
"""

import sqlite3
from typing import List, Dict, Any

class CommentManager:
    def __init__(self, db_path: str = "comments.db"):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._init_db()

    def _init_db(self):
        cursor = self.conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                content TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self.conn.commit()

    def add_comment(self, user_id: int, content: str) -> int:
        """
        Добавляет комментарий от пользователя.

        ПРОБЛЕМА: content вставляется без какой-либо очистки или экранирования.
        """
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO comments (user_id, content) VALUES (?, ?)",
            (user_id, content)
        )
        self.conn.commit()
        return cursor.lastrowid

    def get_comments(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Возвращает список комментариев."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT id, user_id, content, created_at FROM comments ORDER BY id DESC LIMIT ?", (limit,))
        rows = cursor.fetchall()
        comments = []
        for row in rows:
            comments.append({
                "id": row[0],
                "user_id": row[1],
                "content": row[2],  # ПРОБЛЕМА: здесь опасный контент может быть передан дальше
                "created_at": row[3]
            })
        return comments

# Пример использования (не часть модуля)
if __name__ == "__main__":
    manager = CommentManager()
    
    # Симуляция добавления комментария с вредоносным скриптом
    user_id = 1
    malicious_content = "<script>alert('XSS');</script> Это мой комментарий."
    comment_id = manager.add_comment(user_id, malicious_content)
    
    # Получение и отображение комментариев (например, в веб-интерфейсе)
    comments = manager.get_comments()
    for comment in comments:
        # ПРЕДПОЛОЖИМ, что мы в веб-приложении просто вставляем content в HTML без экранирования
        print(f"Пользователь {comment['user_id']}: {comment['content']}")