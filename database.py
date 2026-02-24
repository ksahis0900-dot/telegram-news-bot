import sqlite3
import logging
from config import DB_PATH

logger = logging.getLogger(__name__)


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Создаёт таблицу если не существует. Безопасно вызывать несколько раз."""
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sent_articles (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                url      TEXT UNIQUE NOT NULL,
                title    TEXT,
                category TEXT,
                sent_at  DATETIME DEFAULT (datetime('now', 'localtime'))
            )
        """)
        conn.commit()
    logger.info("База данных инициализирована: %s", DB_PATH)


def is_sent(url: str) -> bool:
    """Возвращает True если статья с таким URL уже была отправлена."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT EXISTS(SELECT 1 FROM sent_articles WHERE url = ?)", (url,)
        ).fetchone()
        return bool(row[0])


def mark_sent(url: str, title: str = "", category: str = "") -> None:
    """Записывает URL как отправленный. INSERT OR IGNORE — нет ошибки при дублях."""
    with get_connection() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO sent_articles (url, title, category) VALUES (?, ?, ?)",
            (url, title, category),
        )
        conn.commit()
    logger.debug("Отмечено как отправлено: %s", url)
