import time
import logging
from datetime import datetime

import pytz

from config import POSTING_TIMES, LOG_LEVEL, ACTIVE_CATEGORIES
from database import init_db, mark_sent
from fetcher import get_best_article
from poster import send_article

# ---- Настройка логирования ----
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("bot.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)

MOSCOW_TZ = pytz.timezone("Europe/Moscow")


def _now_msk() -> str:
    """Текущее время по Москве в формате HH:MM."""
    return datetime.now(MOSCOW_TZ).strftime("%H:%M")


def post_one(category: str) -> None:
    """
    Публикует одну статью для указанной категории.
    Используется при ротационном постинге (1 пост = 1 запуск).
    """
    logger.info(
        "=== Публикация [%s] — %s МСК ===",
        category,
        datetime.now(MOSCOW_TZ).strftime("%H:%M %d.%m.%Y"),
    )

    try:
        article = get_best_article(category)
        if article is None:
            logger.warning("Нет новых статей для категории: %s", category)
            return

        success = send_article(article)
        if success:
            mark_sent(article["url"], article.get("title", ""), category)
            logger.info("Опубликовано [%s]: %s", category, article["title"])
        else:
            logger.error("Не удалось опубликовать статью для: %s", category)

    except Exception:
        logger.exception("Неожиданная ошибка в категории %s", category)


def run_scheduler() -> None:
    """
    Главный цикл планировщика. Проверяет каждые 30 секунд совпадение
    текущего московского времени с расписанием.

    Каждый запуск публикует 1 статью — ротация по ACTIVE_CATEGORIES.
    Пример: 10 слотов/день × 20 категорий = полный круг за 2 дня.

    Используем ручной цикл с pytz вместо библиотеки schedule:
    schedule работает по локальному времени сервера. На VPS с UTC это
    приводит к публикации в неправильное время (сдвиг на 3 часа).
    """
    last_fired: set[str] = set()
    post_index: int = 0  # сколько постов сделано — для ротации категорий

    logger.info(
        "Бот запущен. Расписание (МСК): %s | Категорий в ротации: %d",
        ", ".join(POSTING_TIMES),
        len(ACTIVE_CATEGORIES),
    )

    while True:
        now = _now_msk()

        if now in POSTING_TIMES and now not in last_fired:
            last_fired.add(now)
            category = ACTIVE_CATEGORIES[post_index % len(ACTIVE_CATEGORIES)]
            post_index += 1
            post_one(category)

        # Сброс в полночь чтобы публиковать снова на следующий день
        if now == "00:00":
            last_fired.clear()

        time.sleep(30)


if __name__ == "__main__":
    logger.info("Инициализация Telegram News Bot...")
    init_db()

    # Раскомментировать для немедленной тестовой публикации:
    # post_one(ACTIVE_CATEGORIES[0])

    run_scheduler()
