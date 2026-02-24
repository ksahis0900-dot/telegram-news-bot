import feedparser
import requests
from bs4 import BeautifulSoup
import logging
from typing import Optional
from datetime import datetime

from config import RSS_FEEDS, REQUEST_TIMEOUT
from database import is_sent
from rewriter import rewrite
from imagegen import generate_news_image

logger = logging.getLogger(__name__)

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

# ---------------------------------------------------------------------------
# Ключевые слова для фильтрации статей по релевантности категории.
# Проверяется заголовок + описание (lowercase). Достаточно одного совпадения.
# ---------------------------------------------------------------------------
CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "tech": [
        "технолог", "софт", "приложен", "разработ", "программ", "код",
        "апдейт", "обновлен", "сервис", "платформ", "api", "linux",
        "windows", "android", "ios", "процессор", "чип", "сервер",
    ],
    "ai": [
        "нейросет", "искусственн", "ии ", " ai", "gpt", "llm",
        "генератив", "машинн обучен", "deepseek", "chatgpt", "claude",
        "copilot", "нейронн", "трансформер", "языков модел",
    ],
    "science": [
        "учёные", "ученые", "исследован", "открыти", "эксперимент",
        "научн", "физик", "химик", "биолог", "теори", "лаборатори",
    ],
    "space": [
        "космос", "космическ", "ракет", "орбит", "спутник", "nasa",
        "spacex", "роскосмос", "астронавт", "космонавт", "мкс",
        "марс", "луна", "звезд", "планет", "телескоп", "астероид",
    ],
    "security": [
        "хакер", "взлом", "уязвим", "кибер", "безопасн", "вирус",
        "атак", "утечк", "фишинг", "малвар", "шифрован", "троян",
    ],
    "crypto": [
        "крипт", "биткоин", "bitcoin", "ethereum", "блокчейн",
        "токен", "nft", "майнинг", "btc", "eth", "defi", "web3",
        "монет", "кошелёк", "кошелек", "стейблкоин", "альткоин",
    ],
    "health": [
        "здоров", "медицин", "врач", "лечен", "болезн", "вакцин",
        "диагноз", "препарат", "пациент", "клиник", "симптом",
    ],
    "sport": [
        "футбол", "хоккей", "баскетбол", "матч", "чемпионат",
        "олимпи", "спортсмен", "турнир", "лига", "гол", "тренер",
    ],
    "gaming": [
        "игр", "game", "playstation", "xbox", "steam", "геймер",
        "rpg", "шутер", "релиз", "nintendo", "консол", "киберспорт",
    ],
    "cinema": [
        "фильм", "сериал", "кино", "актёр", "актер", "режиссёр",
        "режиссер", "трейлер", "прокат", "netflix", "disney", "премьер",
    ],
    "auto": [
        "автомобил", "машин", "электромобил", "tesla", "авто",
        "двигател", "бензин", "водител", "кроссовер", "седан",
        "электрокар", "гибрид", "автопилот",
    ],
    "robots": [
        "робот", "дрон", "автоматиз", "беспилотн", "манипулятор",
        "андроид", "гуманоид", "бостон динамикс",
    ],
    "gadgets": [
        "гаджет", "смартфон", "iphone", "samsung", "xiaomi",
        "наушник", "планшет", "ноутбук", "часы", "устройств",
        "pixel", "oneplus", "apple watch", "airpods",
    ],
    "biotech": [
        "биотехнолог", "геном", "днк", "клетк", "стволов",
        "мутаци", "crispr", "фермент", "генетик", "генн терап",
    ],
    "business": [
        "бизнес", "стартап", "инвестиц", "компани", "предприниматель",
        "выручк", "прибыл", "ipo", "сделк", "венчур", "акци",
    ],
    "world": [
        "стран", "президент", "правительств", "дипломат", "санкци",
        "конфликт", "переговор", "саммит", "оон", "нато", "война",
    ],
    "economy": [
        "экономик", "инфляци", "курс", "рубл", "доллар", "банк",
        "процентн", "ставк", "бюджет", "ввп", "минфин", "цб",
    ],
    "ecology": [
        "эколог", "климат", "углерод", "выброс", "возобновляем",
        "солнечн", "ветряк", "переработ", "загрязнен", "парников",
    ],
    "culture": [
        "культур", "музе", "выставк", "театр", "концерт", "музык",
        "искусств", "артист", "фестивал", "литератур",
    ],
    "internet": [
        "соцсет", "telegram", "instagram", "youtube", "tiktok",
        "интернет", "блогер", "подписчик", "контент", "онлайн",
    ],
}


def _matches_category(title: str, summary: str, category: str) -> bool:
    """Проверяет, релевантна ли статья категории по ключевым словам."""
    keywords = CATEGORY_KEYWORDS.get(category)
    if not keywords:
        return True  # нет ключевых слов — пропускаем всё

    text = f"{title} {summary}".lower()
    return any(kw in text for kw in keywords)


def fetch_feed(feed_url: str) -> list[dict]:
    """
    Парсит RSS-ленту и возвращает список статей.
    feedparser сам обрабатывает кривой XML и редиректы.
    """
    try:
        parsed = feedparser.parse(
            feed_url,
            agent=_HEADERS["User-Agent"],
            request_headers={"Accept": "application/rss+xml, application/xml, text/xml"},
        )
    except Exception as e:
        logger.warning("Ошибка feedparser для %s: %s", feed_url, e)
        return []

    if parsed.bozo and parsed.bozo_exception:
        logger.debug("Некорректный XML (bozo) %s: %s", feed_url, parsed.bozo_exception)

    articles = []
    for entry in parsed.entries:
        url = entry.get("link", "").strip()
        if not url:
            continue
        articles.append(
            {
                "url": url,
                "title": entry.get("title", "Без заголовка").strip(),
                "summary": _clean_summary(
                    entry.get("summary", entry.get("description", ""))
                ),
                "published_parsed": entry.get("published_parsed"),
                "source_name": "",
            }
        )
    return articles


def _clean_summary(raw: str) -> str:
    """Снимает HTML-теги и обрезает до 500 символов (больше контекста для копирайта)."""
    if not raw:
        return ""
    text = BeautifulSoup(raw, "html.parser").get_text(separator=" ")
    text = " ".join(text.split())
    return text[:500]


def get_best_article(category: str) -> Optional[dict]:
    """
    Собирает статьи из всех лент категории, фильтрует уже отправленные
    и нерелевантные по ключевым словам, сортирует по дате.
    Возвращает свежайшую релевантную статью или None.
    """
    candidates = []

    for feed_cfg in RSS_FEEDS:
        if feed_cfg["category"] != category:
            continue
        articles = fetch_feed(feed_cfg["url"])
        for art in articles:
            if is_sent(art["url"]):
                continue
            if not _matches_category(art["title"], art["summary"], category):
                continue
            art["source_name"] = feed_cfg["name"]
            art["category"] = category
            candidates.append(art)

    if not candidates:
        logger.warning("Нет релевантных статей для категории: %s", category)
        return None

    def sort_key(a: dict):
        pt = a.get("published_parsed")
        if pt is None:
            return datetime.min
        try:
            return datetime(*pt[:6])
        except Exception:
            return datetime.min

    candidates.sort(key=sort_key, reverse=True)
    best = candidates[0]

    # Копирайт текста
    best["rewritten_text"] = rewrite(best["title"], best["summary"], category)

    # Генерация AI-изображения → fallback на og:image со страницы
    ai_image = generate_news_image(best["title"], category)
    if ai_image:
        best["image_url"] = ai_image
        logger.info("Лучшая статья [%s]: «%s» / %s (фото: AI)", category, best["title"], best["source_name"])
    else:
        best["image_url"] = _extract_og_image(best["url"])
        logger.info(
            "Лучшая статья [%s]: «%s» / %s (фото: %s)",
            category, best["title"], best["source_name"],
            "og:image" if best["image_url"] else "нет",
        )

    return best


def _extract_og_image(article_url: str) -> Optional[str]:
    """
    Скрапит страницу статьи и возвращает URL изображения из og:image.
    Fallback на twitter:image. Возвращает None при любой ошибке.
    """
    try:
        resp = requests.get(
            article_url,
            timeout=REQUEST_TIMEOUT,
            headers=_HEADERS,
            allow_redirects=True,
        )
        resp.raise_for_status()
    except requests.RequestException as e:
        logger.warning("Не удалось получить страницу для og:image (%s): %s", article_url, e)
        return None

    soup = BeautifulSoup(resp.text, "html.parser")

    og = soup.find("meta", property="og:image")
    if og and og.get("content"):
        return og["content"].strip()

    tw = soup.find("meta", attrs={"name": "twitter:image"})
    if tw and tw.get("content"):
        return tw["content"].strip()

    return None
