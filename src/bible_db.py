import sqlite3
import threading
from pathlib import Path
from typing import Iterable


class BibleDB:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        self._ensure_user_highlights_table()

    def close(self) -> None:
        self.conn.close()

    def _ensure_user_highlights_table(self) -> None:
        with self._lock:
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS user_highlights (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    translation_id INTEGER NOT NULL,
                    book_name TEXT NOT NULL,
                    chapter_num INTEGER NOT NULL,
                    verse_num INTEGER NOT NULL,
                    color TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE (translation_id, book_name, chapter_num, verse_num),
                    FOREIGN KEY (translation_id) REFERENCES translations(id)
                )
                """
            )
            self.conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_user_highlights_lookup
                ON user_highlights (translation_id, book_name, chapter_num, verse_num)
                """
            )
            self.conn.commit()

    def _has_fts(self) -> bool:
        with self._lock:
            row = self.conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='verses_fts'"
            ).fetchone()
        return row is not None

    def _get_translation_id(self, lang: str) -> int | None:
        with self._lock:
            row = self.conn.execute(
                "SELECT id FROM translations WHERE lang = ?",
                (lang,),
            ).fetchone()
        return row["id"] if row else None

    def get_books(self, lang: str) -> list[str]:
        translation_id = self._get_translation_id(lang)
        if translation_id is None:
            return []
        with self._lock:
            rows = self.conn.execute(
                """
                SELECT book_name
                FROM verses
                WHERE translation_id = ?
                GROUP BY book_name
                ORDER BY MIN(id)
                """,
                (translation_id,),
            ).fetchall()
        return [row["book_name"] for row in rows]

    def get_chapters(self, book: str, lang: str) -> list[int]:
        translation_id = self._get_translation_id(lang)
        if translation_id is None:
            return []
        with self._lock:
            rows = self.conn.execute(
                """
                SELECT DISTINCT chapter_num
                FROM verses
                WHERE translation_id = ? AND book_name = ?
                ORDER BY chapter_num
                """,
                (translation_id, book),
            ).fetchall()
        return [row["chapter_num"] for row in rows]

    def get_verse_numbers(self, book: str, chapter: int, lang: str) -> list[int]:
        translation_id = self._get_translation_id(lang)
        if translation_id is None:
            return []
        with self._lock:
            rows = self.conn.execute(
                """
                SELECT verse_num
                FROM verses
                WHERE translation_id = ? AND book_name = ? AND chapter_num = ?
                ORDER BY verse_num
                """,
                (translation_id, book, chapter),
            ).fetchall()
        return [row["verse_num"] for row in rows]

    def get_chapter_text(
        self, book: str, chapter: int, lang: str
    ) -> Iterable[tuple[int, str]]:
        translation_id = self._get_translation_id(lang)
        if translation_id is None:
            return []
        with self._lock:
            rows = self.conn.execute(
                """
                SELECT verse_num, text
                FROM verses
                WHERE translation_id = ? AND book_name = ? AND chapter_num = ?
                ORDER BY verse_num
                """,
                (translation_id, book, chapter),
            ).fetchall()
        return [(row["verse_num"], row["text"]) for row in rows]

    def search_verses(
        self, query: str, lang: str, limit: int = 100
    ) -> list[tuple[str, int, int, str]]:
        translation_id = self._get_translation_id(lang)
        if translation_id is None or not query.strip():
            return []
        query_text = query.strip()
        with self._lock:
            if self._has_fts():
                rows = self.conn.execute(
                    """
                    SELECT v.book_name, v.chapter_num, v.verse_num, v.text
                    FROM verses_fts f
                    JOIN verses v ON v.id = f.rowid
                    WHERE v.translation_id = ? AND f MATCH ?
                    LIMIT ?
                    """,
                    (translation_id, query_text, limit),
                ).fetchall()
            else:
                like_query = f"%{query_text}%"
                rows = self.conn.execute(
                    """
                    SELECT book_name, chapter_num, verse_num, text
                    FROM verses
                    WHERE translation_id = ? AND text LIKE ? COLLATE NOCASE
                    LIMIT ?
                    """,
                    (translation_id, like_query, limit),
                ).fetchall()
        return [
            (row["book_name"], row["chapter_num"], row["verse_num"], row["text"])
            for row in rows
        ]

    def get_highlights_for_chapter(
        self, book: str, chapter: int, lang: str
    ) -> dict[int, str]:
        translation_id = self._get_translation_id(lang)
        if translation_id is None:
            return {}
        with self._lock:
            rows = self.conn.execute(
                """
                SELECT verse_num, color
                FROM user_highlights
                WHERE translation_id = ? AND book_name = ? AND chapter_num = ?
                """,
                (translation_id, book, chapter),
            ).fetchall()
        return {row["verse_num"]: row["color"] for row in rows}

    def toggle_highlight(
        self, book: str, chapter: int, verse: int, lang: str, color: str
    ) -> bool:
        translation_id = self._get_translation_id(lang)
        if translation_id is None:
            return False
        with self._lock:
            existing = self.conn.execute(
                """
                SELECT id FROM user_highlights
                WHERE translation_id = ? AND book_name = ? AND chapter_num = ?
                AND verse_num = ?
                """,
                (translation_id, book, chapter, verse),
            ).fetchone()
            if existing:
                self.conn.execute(
                    "DELETE FROM user_highlights WHERE id = ?",
                    (existing["id"],),
                )
                self.conn.commit()
                return False
            self.conn.execute(
                """
                INSERT INTO user_highlights
                (translation_id, book_name, chapter_num, verse_num, color)
                VALUES (?, ?, ?, ?, ?)
                """,
                (translation_id, book, chapter, verse, color),
            )
            self.conn.commit()
            return True

    def set_highlight(
        self, book: str, chapter: int, verse: int, lang: str, color: str
    ) -> None:
        translation_id = self._get_translation_id(lang)
        if translation_id is None:
            return
        with self._lock:
            self.conn.execute(
                """
                INSERT OR REPLACE INTO user_highlights
                (translation_id, book_name, chapter_num, verse_num, color)
                VALUES (?, ?, ?, ?, ?)
                """,
                (translation_id, book, chapter, verse, color),
            )
            self.conn.commit()
