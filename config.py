import os
from dotenv import load_dotenv

load_dotenv()

# --- Обязательные настройки (KeyError = понятная ошибка при запуске) ---
BOT_TOKEN: str = os.environ["TELEGRAM_BOT_TOKEN"]
CHANNEL_ID: str = os.environ["TELEGRAM_CHANNEL_ID"]

# --- Опциональные настройки с дефолтами ---
DB_PATH: str = os.getenv("DB_PATH", "sent_articles.db")
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
POSTING_TIMES: list[str] = os.getenv(
    "POSTING_TIMES", "09:00,10:20,11:40,13:00,14:20,15:40,17:00,18:20,19:40,21:00"
).split(",")

# --- Telegram Bot API ---
TELEGRAM_API_BASE: str = f"https://api.telegram.org/bot{BOT_TOKEN}"

# --- Тайм-аут HTTP-запросов (секунды) ---
REQUEST_TIMEOUT: int = 15

# --- Лимиты Telegram ---
PHOTO_CAPTION_MAX: int = 1020   # sendPhoto caption limit (Telegram: 1024)
TEXT_MAX: int = 4000            # sendMessage text limit (Telegram: 4096)

# --- kie.ai API (DeepSeek, для рерайта новостей) ---
KIEAI_API_KEY: str = os.getenv("KIEAI_API_KEY", "")

# ---------------------------------------------------------------------------
# RSS-ленты: только русскоязычные источники
# Каждый постинг публикует 1 статью на каждую категорию из ACTIVE_CATEGORIES
# ---------------------------------------------------------------------------
RSS_FEEDS: list[dict] = [

    # 1. Технологии / IT
    {"name": "Хабр",    "url": "https://habr.com/rss/hubs/all/",               "category": "tech"},
    {"name": "3DNews",  "url": "https://3dnews.ru/news/rss/",                  "category": "tech"},
    {"name": "iXBT",    "url": "https://www.ixbt.com/export/news.rss",         "category": "tech"},

    # 2. AI и нейросети
    {"name": "Хабр AI",     "url": "https://habr.com/rss/hub/artificial_intelligence/",  "category": "ai"},
    {"name": "РИА Технологии", "url": "https://ria.ru/export/rss2/technology/index.xml", "category": "ai"},
    {"name": "3DNews",      "url": "https://3dnews.ru/news/rss/",                         "category": "ai"},

    # 3. Наука
    {"name": "N+1",         "url": "https://nplus1.ru/rss",                              "category": "science"},
    {"name": "РИА Наука",   "url": "https://ria.ru/export/rss2/science/index.xml",       "category": "science"},
    {"name": "ПостНаука",   "url": "https://postnauka.ru/rss",                           "category": "science"},

    # 4. Космос
    {"name": "РИА Космос",  "url": "https://ria.ru/export/rss2/cosmos/index.xml",        "category": "space"},
    {"name": "N+1",         "url": "https://nplus1.ru/rss",                              "category": "space"},
    {"name": "Lenta Наука", "url": "https://lenta.ru/rss/news/science/",                 "category": "space"},

    # 5. Кибербезопасность
    {"name": "SecurityLab",    "url": "https://www.securitylab.ru/rss/",                       "category": "security"},
    {"name": "Хабр InfoSec",   "url": "https://habr.com/rss/hub/information_security/",        "category": "security"},
    {"name": "Anti-Malware.ru","url": "https://www.anti-malware.ru/rss.xml",                    "category": "security"},

    # 6. Криптовалюты
    {"name": "Bits.media",  "url": "https://bits.media/rss/",                            "category": "crypto"},
    {"name": "vc.ru",       "url": "https://vc.ru/rss/all",                              "category": "crypto"},

    # 7. Здоровье / Медицина
    {"name": "РИА Здоровье","url": "https://ria.ru/export/rss2/health/index.xml",        "category": "health"},
    {"name": "N+1",         "url": "https://nplus1.ru/rss",                              "category": "health"},

    # 8. Спорт
    {"name": "Чемпионат",      "url": "https://www.championat.com/rss/news.rss",         "category": "sport"},
    {"name": "Спорт-Экспресс", "url": "https://www.sport-express.ru/rss/",               "category": "sport"},
    {"name": "РИА Спорт",      "url": "https://ria.ru/export/rss2/sport/index.xml",      "category": "sport"},

    # 9. Гейминг
    {"name": "DTF",      "url": "https://dtf.ru/rss/all",                                "category": "gaming"},
    {"name": "Игромания","url": "https://www.igromania.ru/rss/news.xml",                 "category": "gaming"},

    # 10. Кино и сериалы
    {"name": "DTF Кино",     "url": "https://dtf.ru/rss/all",                            "category": "cinema"},
    {"name": "РИА Культура", "url": "https://ria.ru/export/rss2/culture/index.xml",      "category": "cinema"},

    # 11. Авто / Электромобили
    {"name": "Autonews", "url": "https://www.autonews.ru/rss/",                           "category": "auto"},
    {"name": "Drom.ru",  "url": "https://www.drom.ru/news/rss/",                          "category": "auto"},

    # 12. Робототехника
    {"name": "Хабр Роботы", "url": "https://habr.com/rss/hub/robots/",                   "category": "robots"},
    {"name": "N+1",          "url": "https://nplus1.ru/rss",                              "category": "robots"},

    # 13. Гаджеты / Устройства
    {"name": "4PDA", "url": "https://4pda.to/feed/",                                      "category": "gadgets"},
    {"name": "iXBT", "url": "https://www.ixbt.com/export/news.rss",                       "category": "gadgets"},

    # 14. Биотехнологии
    {"name": "N+1",       "url": "https://nplus1.ru/rss",                                 "category": "biotech"},
    {"name": "РИА Наука", "url": "https://ria.ru/export/rss2/science/index.xml",          "category": "biotech"},

    # 15. Бизнес и стартапы
    {"name": "vc.ru",        "url": "https://vc.ru/rss/all",                              "category": "business"},
    {"name": "Forbes Russia","url": "https://www.forbes.ru/rss",                          "category": "business"},

    # 16. Мировые события
    {"name": "РИА Мир",  "url": "https://ria.ru/export/rss2/world/index.xml",             "category": "world"},
    {"name": "Lenta Мир","url": "https://lenta.ru/rss/news/world/",                       "category": "world"},

    # 17. Экономика / Финансы
    {"name": "РИА Экономика","url": "https://ria.ru/export/rss2/economy/index.xml",       "category": "economy"},
    {"name": "Forbes Russia", "url": "https://www.forbes.ru/rss",                         "category": "economy"},
    {"name": "vc.ru",         "url": "https://vc.ru/rss/all",                             "category": "economy"},

    # 18. Экология / Зелёная энергетика
    {"name": "РИА Экология","url": "https://ria.ru/export/rss2/ecology/index.xml",        "category": "ecology"},
    {"name": "N+1",          "url": "https://nplus1.ru/rss",                              "category": "ecology"},

    # 19. Культура / Развлечения
    {"name": "РИА Культура", "url": "https://ria.ru/export/rss2/culture/index.xml",       "category": "culture"},
    {"name": "Lenta Культура","url": "https://lenta.ru/rss/news/culture/",                "category": "culture"},

    # 20. Соцсети / Интернет
    {"name": "vc.ru",          "url": "https://vc.ru/rss/all",                            "category": "internet"},
    {"name": "Lenta Интернет", "url": "https://lenta.ru/rss/news/internet/",              "category": "internet"},
    {"name": "Хабр",           "url": "https://habr.com/rss/hubs/all/",                   "category": "internet"},
]

# ---------------------------------------------------------------------------
# Активные категории — ротация при публикации.
# Каждый запуск = 1 пост из следующей по очереди категории.
# Итого: 1 категория × 10 запусков/день = 10 постов/день.
# Порядок определяет очерёдность ротации.
# ---------------------------------------------------------------------------
ACTIVE_CATEGORIES: list[str] = [
    "ai",        # 🤖 AI и нейросети
    "space",     # 🚀 Космос
    "crypto",    # 💰 Криптовалюты
    "security",  # 🔒 Кибербезопасность
    "health",    # 🏥 Здоровье
    "sport",     # ⚽ Спорт
    "gaming",    # 🎮 Гейминг
    "cinema",    # 🎬 Кино и сериалы
    "auto",      # 🚗 Авто
    "robots",    # 🦾 Робототехника
    "gadgets",   # 📱 Гаджеты
    "business",  # 💼 Бизнес
    "world",     # 🌍 Мировые события
    "economy",   # 📈 Экономика
    "ecology",   # 🌱 Экология
    "culture",   # 🎭 Культура
    "tech",      # 💻 Технологии
    "science",   # 🔬 Наука
    "biotech",   # 🧬 Биотехнологии
    "internet",  # 🌐 Интернет
]
