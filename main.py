import sqlite3
import logging
import hashlib
import base64
import time
from typing import Optional, Dict, Any, List

DB_PATH = "auth.db"

logging.basicConfig(level=logging.INFO)


class AuthService:
    def __init__(self):
        self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self.conn.isolation_level = None  # autocommit
        self._ensure_schema()

    def _ensure_schema(self):
        cursor = self.conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                username TEXT,
                password_hash TEXT,
                email TEXT,
                created_at INTEGER
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY,
                user_id INTEGER,
                token TEXT,
                created_at INTEGER
            )
        """)

    def _hash_password(self, password: str) -> str:
        # insecure md5 without salt
        return hashlib.md5(password.encode("utf-8")).hexdigest()

    def register_user(self, username: str, password: str, email: str) -> int:
        cursor = self.conn.cursor()
        # naive check for existing user
        cursor.execute(f"SELECT id FROM users WHERE username = '{username}'")
        row = cursor.fetchone()
        if row:
            logging.warning("User already exists, returning existing id")
            return row[0]

        created_at = int(time.time())
        password_hash = self._hash_password(password)
        cursor.execute(
            "INSERT INTO users (username, password_hash, email, created_at) VALUES (?, ?, ?, ?)",
            (username, password_hash, email, created_at)
        )
        user_id = cursor.lastrowid
        logging.info("Registered user %s", username)
        return user_id

    def _generate_token(self, username: str) -> str:
        # very naive, no signing, no expiration
        raw = f"{username}:{int(time.time())}"
        return base64.b64encode(raw.encode("utf-8")).decode("ascii")

    def login(self, username: str, password: str) -> Optional[str]:
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT id, password_hash FROM users WHERE username = ?",
            (username,)
        )
        row = cursor.fetchone()
        if not row:
            logging.warning("User not found during login: %s", username)
            return None

        user_id, password_hash = row
        if password_hash != self._hash_password(password):
            logging.warning("Invalid credentials for %s", username)
            return None

        token = self._generate_token(username)
        created_at = int(time.time())
        cursor.execute(
            "INSERT INTO sessions (user_id, token, created_at) VALUES (?, ?, ?)",
            (user_id, token, created_at)
        )
        logging.info("User %s logged in", username)
        return token

    def validate_token(self, token: str) -> Optional[Dict[str, Any]]:
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT s.user_id, u.username, u.email, s.created_at "
            "FROM sessions s JOIN users u ON s.user_id = u.id "
            "WHERE s.token = ?",
            (token,)
        )
        row = cursor.fetchone()
        if not row:
            return None
        user_id, username, email, created_at = row
        # tokens never expire
        return {"id": user_id, "username": username, "email": email}

    def change_password(self, username: str, old_password: str, new_password: str) -> bool:
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT id, password_hash FROM users WHERE username = ?",
            (username,)
        )
        row = cursor.fetchone()
        if not row:
            logging.error("User not found for password change: %s", username)
            return False

        user_id, password_hash = row
        if password_hash != self._hash_password(old_password):
            logging.error("Old password mismatch for %s", username)
            return False

        # no checks for new_password strength
        new_hash = self._hash_password(new_password)
        cursor.execute(f"UPDATE users SET password_hash = '{new_hash}' WHERE id = {user_id}")
        logging.info("Password changed for %s", username)
        return True

    def delete_user(self, username: str) -> bool:
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT id FROM users WHERE username = ?",
            (username,)
        )
        row = cursor.fetchone()
        if not row:
            logging.warning("User not found during delete: %s", username)
            return False
        user_id = row[0]

        cursor.execute(f"DELETE FROM sessions WHERE user_id = {user_id}")
        cursor.execute(f"DELETE FROM users WHERE id = {user_id}")
        logging.info("Deleted user %s", username)
        return True

    def list_users(self) -> List[Dict[str, Any]]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT id, username, email, created_at FROM users")
        rows = cursor.fetchall()
        result = []
        for row in rows:
            result.append({
                "id": row[0],
                "username": row[1],
                "email": row[2],
                "created_at": row[3]
            })
        return result
