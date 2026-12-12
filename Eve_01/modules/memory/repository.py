import sqlite3
import re
from pathlib import Path
from typing import Any


class MemoryRepository:
    """Persistência SQLite, sem regras de negócio."""

    def __init__(self, db_path: str | Path) -> None:
        path = Path(db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(path)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA journal_mode=WAL")
        self._create_schema()

    def _create_schema(self) -> None:
        self._connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS user_profile (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
                text,
                created_at UNINDEXED
            );
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        self._connection.commit()

    def add_memory(self, text: str) -> None:
        self._connection.execute(
            "INSERT INTO memories_fts (text, created_at) VALUES (?, CURRENT_TIMESTAMP)",
            (text,),
        )
        self._connection.commit()

    def search_memories(self, query: str, limit: int = 5) -> list[str]:
        if not query.strip():
            return []
        tokens = re.findall(r"[\wÀ-ÿ]+", query, flags=re.UNICODE)
        if not tokens:
            return []
        terms = " OR ".join(f'"{token.replace(chr(34), chr(34) * 2)}"' for token in tokens)
        rows = self._connection.execute(
            "SELECT text FROM memories_fts WHERE memories_fts MATCH ? "
            "ORDER BY rank LIMIT ?",
            (terms, limit),
        ).fetchall()
        return [str(row["text"]) for row in rows]

    def set_profile(self, key: str, value: str) -> None:
        self._connection.execute(
            "INSERT INTO user_profile (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        self._connection.commit()

    def upsert_profile(self, key: str, value: str) -> None:
        self.set_profile(key, value)

    def get_profile(self) -> dict[str, str]:
        rows = self._connection.execute(
            "SELECT key, value FROM user_profile ORDER BY key"
        ).fetchall()
        return {str(row["key"]): str(row["value"]) for row in rows}

    def fetch_profile(self) -> dict[str, str]:
        return self.get_profile()

    def add_chat_message(self, role: str, content: str) -> None:
        self._connection.execute(
            "INSERT INTO chat_history (role, content) VALUES (?, ?)",
            (role, content),
        )
        self._connection.commit()

    def recent_chat(self, limit: int = 6) -> list[dict[str, str]]:
        rows = self._connection.execute(
            "SELECT role, content FROM chat_history ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [{"role": str(row["role"]), "content": str(row["content"])}
                for row in reversed(rows)]

    def close(self) -> None:
        self._connection.close()
