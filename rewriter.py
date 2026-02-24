import logging
from typing import Optional

import requests

from config import KIEAI_API_KEY

logger = logging.getLogger(__name__)

# Эндпоинт kie.ai (OpenAI-совместимый)
KIEAI_API_URL = "https://kieai.erweima.ai/api/v1/chat/completions"

# Контекст категории для промпта
CATEGORY_CONTEXT: dict[str, str] = {
    "tech":     "технологии и IT",
    "ai":       "искусственный интеллект и нейросети",
    "science":  "наука и открытия",
    "space":    "космос и астрономия",
    "security": "кибербезопасность",
    "crypto":   "криптовалюты и блокчейн",
    "health":   "медицина и здоровье",
    "sport":    "спорт",
    "gaming":   "видеоигры и геймерская культура",
    "cinema":   "кино и сериалы",
    "auto":     "автомобили и электромобили",
    "robots":   "робототехника",
    "gadgets":  "гаджеты и устройства",
    "biotech":  "биотехнологии",
    "business": "бизнес и стартапы",
    "world":    "мировые события",
    "economy":  "экономика и финансы",
    "ecology":  "экология и зелёная энергетика",
    "culture":  "культура и развлечения",
    "internet": "интернет и социальные сети",
}


def rewrite(title: str, summary: str, category: str) -> Optional[str]:
    """
    Пишет полноценный копирайт-пост для Telegram-канала на основе новости.
    Использует DeepSeek через kie.ai API.

    Возвращает готовый текст поста или None при ошибке.
    """
    if not KIEAI_API_KEY:
        logger.debug("KIEAI_API_KEY не задан — копирайт пропущен")
        return None

    context = CATEGORY_CONTEXT.get(category, "новости")
    raw = f"Заголовок: {title}\nОписание: {summary}" if summary else f"Заголовок: {title}"

    prompt = (
        f"Ты — копирайтер популярного Telegram-канала на тему «{context}».\n\n"
        f"Напиши полноценный пост для канала на основе этой новости.\n\n"
        f"Требования к посту:\n"
        f"- Пиши на русском языке\n"
        f"- Объём: 5–8 предложений (400–700 символов)\n"
        f"- Начни с цепляющей фразы, которая привлечёт внимание\n"
        f"- Раскрой суть новости подробно — что произошло, почему это важно\n"
        f"- Добавь контекст или интересный факт, если уместно\n"
        f"- Заверши вовлекающим вопросом или мыслью для обсуждения\n"
        f"- Стиль: живой, дружелюбный, как будто общаешься с умной аудиторией\n"
        f"- Не упоминай источник, издание или сайт\n"
        f"- Не используй: «по данным», «сообщается», «стало известно», «эксперты отмечают»\n"
        f"- Не ставь заголовок отдельно — сразу начинай текст\n"
        f"- Можно использовать 1–2 эмодзи в тексте, но не в начале\n\n"
        f"{raw}"
    )

    try:
        resp = requests.post(
            KIEAI_API_URL,
            headers={
                "Authorization": f"Bearer {KIEAI_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": "deepseek-chat",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 700,
                "temperature": 0.85,
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        result = data["choices"][0]["message"]["content"].strip()
        logger.debug("Копирайт выполнен (%d символов)", len(result))
        return result

    except Exception as e:
        logger.warning("Ошибка копирайта через kie.ai/DeepSeek: %s", e)
        return None
