import os
from dotenv import load_dotenv

load_dotenv()

# ── RSS feeds (no API key needed) ─────────────────────────────────────────────
RSS_FEEDS = [
    {"id": "cnbc",         "name": "CNBC",              "url": "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100003114"},
    {"id": "cnbc-fin",     "name": "CNBC Finance",      "url": "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10000664"},
    {"id": "bbc",          "name": "BBC Business",      "url": "https://feeds.bbci.co.uk/news/business/rss.xml"},
    {"id": "nyt",          "name": "NY Times Business", "url": "https://rss.nytimes.com/services/xml/rss/nyt/Business.xml"},
    {"id": "guardian",     "name": "The Guardian",      "url": "https://www.theguardian.com/business/rss"},
    {"id": "marketwatch",  "name": "MarketWatch",       "url": "https://feeds.content.dowjones.io/public/rss/mw_topstories"},
    {"id": "ft",           "name": "Financial Times",   "url": "https://www.ft.com/rss/home"},
    {"id": "economist",    "name": "The Economist",     "url": "https://www.economist.com/finance-and-economics/rss.xml"},
    {"id": "bloomberg",    "name": "Bloomberg Markets", "url": "https://feeds.bloomberg.com/markets/news.rss"},
    {"id": "techcrunch",   "name": "TechCrunch",        "url": "https://techcrunch.com/feed/"},
    {"id": "fortune",      "name": "Fortune",           "url": "https://fortune.com/feed/"},
    {"id": "yahoo-finance","name": "Yahoo Finance",     "url": "https://finance.yahoo.com/news/rssindex"},
    {"id": "nasdaq",       "name": "Nasdaq",            "url": "https://www.nasdaq.com/feed/rssoutbound?category=Markets"},
    {"id": "axios",        "name": "Axios",             "url": "https://api.axios.com/feed/"},
    {"id": "seeking-alpha",    "name": "Seeking Alpha",       "url": "https://seekingalpha.com/market_currents.xml"},
    {"id": "cnbc-world",       "name": "CNBC World Markets",  "url": "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100727362"},
    {"id": "politico",         "name": "Politico Economy",    "url": "https://rss.politico.com/economy.xml"},
    {"id": "business-insider", "name": "Business Insider",    "url": "https://markets.businessinsider.com/rss/news"},
]

# How far back to include articles (seconds). Default: 1 hour.
LOOKBACK_SECONDS = int(os.getenv("LOOKBACK_SECONDS", str(60 * 60)))

# Seconds between full poll cycles
POLL_INTERVAL_SECONDS = int(os.getenv("POLL_INTERVAL_SECONDS", "900"))  # 15 min

# HTTP timeout per feed request
FETCH_TIMEOUT = int(os.getenv("FETCH_TIMEOUT", "15"))

# ── OpenAI ─────────────────────────────────────────────────────────────────────
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# Significance threshold (1–10). Articles scoring >= this are forwarded.
SIGNIFICANCE_THRESHOLD = int(os.getenv("SIGNIFICANCE_THRESHOLD", "7"))

# ── Telegram ───────────────────────────────────────────────────────────────────
# Bot token from @BotFather
TELEGRAM_BOT_TOKEN  = os.environ["TELEGRAM_BOT_TOKEN"]
# Channel ID — use @yourchannel username or the numeric ID (e.g. -1001234567890)
TELEGRAM_CHANNEL_ID = os.environ["TELEGRAM_CHANNEL_ID"]

# ── Persistence ────────────────────────────────────────────────────────────────
SEEN_IDS_PATH = os.getenv("SEEN_IDS_PATH", os.path.join(os.path.dirname(__file__), "..", "data", "seen_ids.json"))
