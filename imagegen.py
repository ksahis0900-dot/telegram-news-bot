import logging
import time
from typing import Optional

import requests

from config import KIEAI_API_KEY

logger = logging.getLogger(__name__)

FLUX_API_BASE = "https://api.kie.ai/api/v1/flux/kontext"
POLL_INTERVAL = 4       # секунд между проверками
MAX_POLLS = 15          # макс ~60 секунд ожидания

# Контекст для промптов генерации изображений
_CATEGORY_VISUAL: dict[str, str] = {
    "tech":     "technology, computers, digital innovation",
    "ai":       "artificial intelligence, neural networks, futuristic AI",
    "science":  "science, laboratory, research discovery",
    "space":    "outer space, cosmos, stars and planets",
    "security": "cybersecurity, digital lock, hacker protection",
    "crypto":   "cryptocurrency, blockchain, digital coins",
    "health":   "healthcare, medicine, wellness",
    "sport":    "sports, athletes, competition",
    "gaming":   "video games, gaming controllers, esports",
    "cinema":   "cinema, film, movie production",
    "auto":     "automobiles, electric vehicles, futuristic cars",
    "robots":   "robotics, humanoid robots, automation",
    "gadgets":  "gadgets, smartphones, modern devices",
    "biotech":  "biotechnology, DNA, genetics laboratory",
    "business": "business, startups, office innovation",
    "world":    "world news, global events, geopolitics",
    "economy":  "economy, finance, stock market charts",
    "ecology":  "ecology, green energy, nature conservation",
    "culture":  "culture, arts, entertainment",
    "internet": "social media, internet, digital communication",
}


def generate_news_image(title: str, category: str) -> Optional[str]:
    """
    Генерирует изображение для новости через Flux Kontext (kie.ai).

    Возвращает URL готового изображения или None при ошибке/таймауте.
    Изображения хранятся на серверах kie.ai 14 дней (Telegram кэширует навсегда).
    """
    if not KIEAI_API_KEY:
        logger.debug("KIEAI_API_KEY не задан — генерация изображения пропущена")
        return None

    visual_context = _CATEGORY_VISUAL.get(category, "news, editorial")

    prompt = (
        f"Professional editorial illustration for a news channel post. "
        f"Topic: {title}. "
        f"Visual theme: {visual_context}. "
        f"Style: modern clean digital illustration, vibrant colors, "
        f"no text, no watermarks, no logos, magazine quality composition. "
        f"Aspect ratio suitable for Telegram post."
    )

    # 1. Отправляем запрос на генерацию
    try:
        resp = requests.post(
            f"{FLUX_API_BASE}/generate",
            headers={
                "Authorization": f"Bearer {KIEAI_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "prompt": prompt,
                "aspectRatio": "16:9",
                "model": "flux-kontext-pro",
                "outputFormat": "jpeg",
            },
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        logger.warning("Ошибка запроса генерации изображения: %s", e)
        return None

    task_id = data.get("data", {}).get("taskId")
    if not task_id:
        logger.warning("Не получен taskId от Flux API: %s", data)
        return None

    logger.info("Flux генерация запущена: %s", task_id)

    # 2. Поллинг результата
    headers = {
        "Authorization": f"Bearer {KIEAI_API_KEY}",
    }

    for attempt in range(MAX_POLLS):
        time.sleep(POLL_INTERVAL)

        try:
            status_resp = requests.get(
                f"{FLUX_API_BASE}/record-info",
                params={"taskId": task_id},
                headers=headers,
                timeout=10,
            )
            status_resp.raise_for_status()
            status_data = status_resp.json()
        except Exception as e:
            logger.warning("Ошибка проверки статуса генерации: %s", e)
            continue

        record = status_data.get("data", {})
        flag = record.get("successFlag", 0)

        if flag == 1:
            # Успех — извлекаем URL изображения
            image_url = record.get("response", {}).get("resultImageUrl")
            if image_url:
                logger.info("Изображение готово (%d сек): %s", (attempt + 1) * POLL_INTERVAL, image_url[:80])
                return image_url
            logger.warning("successFlag=1 но нет resultImageUrl: %s", record)
            return None

        if flag >= 2:
            logger.warning("Генерация изображения не удалась (flag=%d): %s", flag, record)
            return None

        logger.debug("Генерация в процессе (попытка %d/%d)...", attempt + 1, MAX_POLLS)

    logger.warning("Таймаут генерации изображения для: %s", task_id)
    return None
