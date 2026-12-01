# ============================================================================
# ClipPenguin — SQLite Storage Backend
# Author:    ekoahamdutivnasti
# Website:   https://ekoahamdutivnasti.com/
# Instagram: https://www.instagram.com/ekoahamdutivnasti/?hl=en
# Copyright (c) 2026 ekoahamdutivnasti. All Rights Reserved.
# Unauthorized copying, redistribution, or modification without permission is prohibited.
# ============================================================================
"""SQLite storage backend for ClipPenguin."""

from __future__ import annotations

import hashlib
import os
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional


@dataclass
class ClipItem:
    id: int
    item_type: str  # "text" or "image"
    content: str  # text content or image description
    image_path: Optional[str]
    content_hash: str
    is_pinned: bool
    title: str
    created_at: float
    updated_at: float


class Storage:
    """Persistent storage for clipboard history, saved items, emojis, and settings."""

    def __init__(self, data_dir: Optional[Path] = None) -> None:
        if data_dir is None:
            xdg = os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share"))
            data_dir = Path(xdg) / "clippenguin"

        self.data_dir = Path(data_dir)
        self.images_dir = self.data_dir / "images"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.images_dir.mkdir(parents=True, exist_ok=True)

        self.db_path = self.data_dir / "clippenguin.db"
        self.conn = sqlite3.connect(
            str(self.db_path), timeout=5.0, check_same_thread=False
        )
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL;")
        self.conn.execute("PRAGMA busy_timeout=5000;")
        self._init_schema()

    def _init_schema(self) -> None:
        with self.conn:
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS clips (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_type TEXT NOT NULL,
                    content TEXT NOT NULL,
                    image_path TEXT,
                    content_hash TEXT NOT NULL UNIQUE,
                    is_pinned INTEGER NOT NULL DEFAULT 0,
                    title TEXT NOT NULL DEFAULT '',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS recent_emojis (
                    emoji TEXT PRIMARY KEY,
                    use_count INTEGER NOT NULL DEFAULT 1,
                    last_used REAL NOT NULL
                )
                """
            )
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )

    # ── Settings ──────────────────────────────────────────────────────────

    def get_setting(self, key: str, default: str = "") -> str:
        row = self.conn.execute(
            "SELECT value FROM settings WHERE key = ?", (key,)
        ).fetchone()
        return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )

    # ── Clipboard Items ───────────────────────────────────────────────────

    def _row_to_clip(self, row: sqlite3.Row) -> ClipItem:
        return ClipItem(
            id=row["id"],
            item_type=row["item_type"],
            content=row["content"],
            image_path=row["image_path"],
            content_hash=row["content_hash"],
            is_pinned=bool(row["is_pinned"]),
            title=row["title"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def add_text_clip(
        self, text: str, is_pinned: bool = False, title: str = ""
    ) -> Optional[ClipItem]:
        if not text or not text.strip():
            return None
        content_hash = hashlib.sha256(f"text:{text}".encode("utf-8")).hexdigest()
        now = time.time()

        with self.conn:
            existing = self.conn.execute(
                "SELECT * FROM clips WHERE content_hash = ?", (content_hash,)
            ).fetchone()
            if existing:
                new_pinned = 1 if (existing["is_pinned"] or is_pinned) else 0
                new_title = title if title else existing["title"]
                self.conn.execute(
                    "UPDATE clips SET updated_at = ?, is_pinned = ?, title = ? WHERE id = ?",
                    (now, new_pinned, new_title, existing["id"]),
                )
                row = self.conn.execute(
                    "SELECT * FROM clips WHERE id = ?", (existing["id"],)
                ).fetchone()
            else:
                cur = self.conn.execute(
                    """
                    INSERT INTO clips (item_type, content, image_path, content_hash, is_pinned, title, created_at, updated_at)
                    VALUES ('text', ?, NULL, ?, ?, ?, ?, ?)
                    """,
                    (text, content_hash, 1 if is_pinned else 0, title, now, now),
                )
                row = self.conn.execute(
                    "SELECT * FROM clips WHERE id = ?", (cur.lastrowid,)
                ).fetchone()

        self._trim_history()
        return self._row_to_clip(row)

    def add_image_clip(
        self, png_bytes: bytes, width: int = 0, height: int = 0, is_pinned: bool = False
    ) -> Optional[ClipItem]:
        if not png_bytes:
            return None
        content_hash = hashlib.sha256(b"image:" + png_bytes).hexdigest()
        now = time.time()
        label = f"Image ({width}×{height})" if width and height else "Screenshot / Image"

        with self.conn:
            existing = self.conn.execute(
                "SELECT * FROM clips WHERE content_hash = ?", (content_hash,)
            ).fetchone()
            if existing:
                self.conn.execute(
                    "UPDATE clips SET updated_at = ? WHERE id = ?",
                    (now, existing["id"]),
                )
                row = self.conn.execute(
                    "SELECT * FROM clips WHERE id = ?", (existing["id"],)
                ).fetchone()
            else:
                img_file = self.images_dir / f"{content_hash[:24]}.png"
                img_file.write_bytes(png_bytes)
                cur = self.conn.execute(
                    """
                    INSERT INTO clips (item_type, content, image_path, content_hash, is_pinned, title, created_at, updated_at)
                    VALUES ('image', ?, ?, ?, ?, '', ?, ?)
                    """,
                    (label, str(img_file), content_hash, 1 if is_pinned else 0, now, now),
                )
                row = self.conn.execute(
                    "SELECT * FROM clips WHERE id = ?", (cur.lastrowid,)
                ).fetchone()

        self._trim_history()
        return self._row_to_clip(row)

    def list_clips(
        self, pinned_only: bool = False, search: str = "", limit: int = 200
    ) -> List[ClipItem]:
        clauses = []
        params: list = []
        if pinned_only:
            clauses.append("is_pinned = 1")
        if search.strip():
            clauses.append("(content LIKE ? OR title LIKE ?)")
            like = f"%{search.strip()}%"
            params.extend([like, like])

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        query = (
            f"SELECT * FROM clips {where} "
            f"ORDER BY is_pinned DESC, updated_at DESC LIMIT ?"
        )
        params.append(limit)
        rows = self.conn.execute(query, params).fetchall()
        return [self._row_to_clip(r) for r in rows]

    def toggle_pin(self, clip_id: int) -> bool:
        row = self.conn.execute(
            "SELECT is_pinned FROM clips WHERE id = ?", (clip_id,)
        ).fetchone()
        if not row:
            return False
        new_state = 0 if row["is_pinned"] else 1
        with self.conn:
            self.conn.execute(
                "UPDATE clips SET is_pinned = ? WHERE id = ?", (new_state, clip_id)
            )
        return bool(new_state)

    def update_clip_title(self, clip_id: int, title: str) -> None:
        with self.conn:
            self.conn.execute(
                "UPDATE clips SET title = ?, is_pinned = 1 WHERE id = ?",
                (title.strip(), clip_id),
            )

    def delete_clip(self, clip_id: int) -> None:
        row = self.conn.execute(
            "SELECT image_path FROM clips WHERE id = ?", (clip_id,)
        ).fetchone()
        with self.conn:
            self.conn.execute("DELETE FROM clips WHERE id = ?", (clip_id,))
        if row and row["image_path"]:
            try:
                Path(row["image_path"]).unlink(missing_ok=True)
            except OSError:
                pass

    def clear_unpinned(self) -> int:
        rows = self.conn.execute(
            "SELECT image_path FROM clips WHERE is_pinned = 0 AND image_path IS NOT NULL"
        ).fetchall()
        with self.conn:
            cur = self.conn.execute("DELETE FROM clips WHERE is_pinned = 0")
            deleted = cur.rowcount
        for r in rows:
            try:
                Path(r["image_path"]).unlink(missing_ok=True)
            except OSError:
                pass
        return deleted

    def _trim_history(self, max_unpinned: int = 100) -> None:
        rows = self.conn.execute(
            """
            SELECT id, image_path FROM clips
            WHERE is_pinned = 0
            ORDER BY updated_at DESC
            LIMIT -1 OFFSET ?
            """,
            (max_unpinned,),
        ).fetchall()
        if not rows:
            return
        ids = [r["id"] for r in rows]
        with self.conn:
            self.conn.executemany("DELETE FROM clips WHERE id = ?", [(i,) for i in ids])
        for r in rows:
            if r["image_path"]:
                try:
                    Path(r["image_path"]).unlink(missing_ok=True)
                except OSError:
                    pass

    # ── Recent Emojis ─────────────────────────────────────────────────────

    def record_emoji(self, emoji: str) -> None:
        now = time.time()
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO recent_emojis (emoji, use_count, last_used)
                VALUES (?, 1, ?)
                ON CONFLICT(emoji) DO UPDATE SET
                    use_count = use_count + 1,
                    last_used = excluded.last_used
                """,
                (emoji, now),
            )

    def get_recent_emojis(self, limit: int = 24) -> List[str]:
        rows = self.conn.execute(
            "SELECT emoji FROM recent_emojis ORDER BY last_used DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [r["emoji"] for r in rows]

    def close(self) -> None:
        self.conn.close()
