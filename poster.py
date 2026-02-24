import requests
import logging
from config import TELEGRAM_API_BASE, CHANNEL_ID, PHOTO_CAPTION_MAX, TEXT_MAX, REQUEST_TIMEOUT

logger = logging.getLogger(__name__)

# Эмодзи и название для каждой категории
CATEGORY_LABELS: dict[str, tuple[str, str]] = {
    "tech":     ("💻", "Технологии и IT"),
    "ai":       ("🤖", "AI и нейросети"),
    "science":  ("🔬", "Наука"),
    "space":    ("🚀", "Космос"),
    "security": ("🔒", "Кибербезопасность"),
    "crypto":   ("💰", "Криптовалюты"),
    "health":   ("🏥", "Здоровье и медицина"),
    "sport":    ("⚽", "Спорт"),
    "gaming":   ("🎮", "Гейминг"),
    "cinema":   ("🎬", "Кино и сериалы"),
    "auto":     ("🚗", "Авто и электромобили"),
    "robots":   ("🦾", "Робототехника"),
    "gadgets":  ("📱", "Гаджеты и устройства"),
    "biotech":  ("🧬", "Биотехнологии"),
    "business": ("💼", "Бизнес и стартапы"),
    "world":    ("🌍", "Мировые события"),
    "economy":  ("📈", "Экономика и финансы"),
    "ecology":  ("🌱", "Экология и энергетика"),
    "culture":  ("🎭", "Культура и развлечения"),
    "internet": ("🌐", "Интернет и соцсети"),
}


def _build_caption(article: dict, max_len: int) -> str:
    """
    Формирует подпись/текст в HTML-разметке.
    max_len определяется способом отправки (фото / текст).
    """
    category = article.get("category", "")
    emoji, label = CATEGORY_LABELS.get(category, ("📰", "Новости"))

    body = article.get("rewritten_text") or article.get("summary", "")

    header = f"{emoji} <b>{label}</b>\n\n"

    available = max_len - len(header)
    if len(body) > available:
        body = body[:max(0, available - 3)] + "..."

    return header + body


def send_article(article: dict) -> bool:
    """
    Отправляет статью в канал.
    Если есть картинка — sendPhoto (caption до 1024 симв).
    Если текст длиннее лимита фото — sendMessage без превью (до 4096 симв).
    Если картинки нет — sendMessage.
    """
    image_url = article.get("image_url")

    body = article.get("rewritten_text") or article.get("summary", "")
    header_len = 30  # примерная длина заголовка категории

    # Если есть картинка И текст помещается в caption — отправляем фото
    if image_url and (len(body) + header_len) <= PHOTO_CAPTION_MAX:
        caption = _build_caption(article, PHOTO_CAPTION_MAX)
        success = _send_photo(image_url, caption)
        if success:
            return True
        logger.warning(
            "sendPhoto не удался, переключаюсь на sendMessage: %s", article["url"]
        )

    # Длинный текст или нет картинки — sendMessage
    text = _build_caption(article, TEXT_MAX)
    return _send_message(text)


def _send_photo(image_url: str, caption: str) -> bool:
    """Отправляет фото с подписью."""
    return _call_api(
        f"{TELEGRAM_API_BASE}/sendPhoto",
        {
            "chat_id": CHANNEL_ID,
            "photo": image_url,
            "caption": caption,
            "parse_mode": "HTML",
        },
    )


def _send_message(text: str) -> bool:
    """Отправляет текстовое сообщение."""
    return _call_api(
        f"{TELEGRAM_API_BASE}/sendMessage",
        {
            "chat_id": CHANNEL_ID,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        },
    )


def _call_api(endpoint: str, payload: dict) -> bool:
    """Единая точка вызова Telegram Bot API. Логирует все ошибки."""
    try:
        resp = requests.post(endpoint, json=payload, timeout=REQUEST_TIMEOUT)
    except requests.RequestException as e:
        logger.error("Сетевая ошибка при вызове Telegram API: %s", e)
        return False

    data = resp.json()
    if resp.status_code == 200 and data.get("ok"):
        logger.info("Telegram API: %s — успешно", endpoint.split("/")[-1])
        return True

    error_code = data.get("error_code", resp.status_code)
    description = data.get("description", "неизвестная ошибка")
    logger.error(
        "Telegram API ошибка [%s]: %s | ключи payload: %s",
        error_code,
        description,
        list(payload.keys()),
    )

    if resp.status_code == 429:
        retry_after = data.get("parameters", {}).get("retry_after", "?")
        logger.warning("Rate limit Telegram. Повтор через %s сек.", retry_after)

    return False
