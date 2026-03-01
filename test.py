"""
Quick sanity-check — run this before docker compose up.

Usage:
    # Test all RSS feeds (no keys needed):
    python test.py --rss

    # Test OpenAI analysis:
    python test.py --openai YOUR_OPENAI_KEY

    # Test Telegram (sends a real message to your channel):
    python test.py --telegram --token BOT_TOKEN --channel @yourchannel

    # Test everything:
    python test.py --rss --openai YOUR_KEY --telegram --token BOT_TOKEN --channel @yourchannel
"""

import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

def ok(msg):      print(f"{GREEN}  ✓ {msg}{RESET}")
def fail(msg):    print(f"{RED}  ✗ {msg}{RESET}")
def warn(msg):    print(f"{YELLOW}  ! {msg}{RESET}")
def section(msg): print(f"\n{BOLD}{msg}{RESET}")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/xml, text/xml, */*",
}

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


# ── 1. RSS feeds ───────────────────────────────────────────────────────────────

def test_rss() -> bool:
    try:
        import feedparser
        import requests
    except ImportError:
        fail("Missing packages. Run: pip install feedparser requests")
        return False

    section("Testing RSS feeds …")
    passed = 0
    failed_feeds = []

    for source in RSS_FEEDS:
        name = source["name"]
        url  = source["url"]
        try:
            resp = requests.get(url, headers=HEADERS, timeout=12)
            if resp.status_code != 200:
                warn(f"{name}: HTTP {resp.status_code}")
                failed_feeds.append(name)
                continue

            feed = feedparser.parse(resp.content)
            count = len(feed.entries)
            if count == 0:
                warn(f"{name}: feed parsed but 0 entries")
                failed_feeds.append(name)
                continue

            latest = feed.entries[0].get("title", "N/A")[:70]
            ok(f"{name} ({count} items) — \"{latest}\"")
            passed += 1

        except Exception as exc:
            fail(f"{name}: {exc}")
            failed_feeds.append(name)

        time.sleep(0.2)

    print()
    ok(f"{passed}/{len(RSS_FEEDS)} feeds working")
    if failed_feeds:
        warn(f"Failed feeds: {', '.join(failed_feeds)}")
        warn("Failed feeds will be skipped at runtime — this is not fatal.")

    return passed > 0


# ── 2. OpenAI ─────────────────────────────────────────────────────────────────

def test_openai(api_key: str) -> bool:
    section("Testing OpenAI …")
    try:
        from openai import OpenAI
    except ImportError:
        fail("openai package not installed. Run: pip install openai")
        return False

    client = OpenAI(api_key=api_key)
    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a financial news analyst. Score significance 1-10 "
                        "and reply ONLY with JSON: "
                        '{"score": <int>, "category": "Markets", "summary": "<string>"}'
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        "Source: Reuters\n"
                        "Headline: Federal Reserve raises interest rates by 50 basis points, "
                        "highest in 20 years, signals further hikes ahead."
                    ),
                },
            ],
            response_format={"type": "json_object"},
            max_tokens=100,
            temperature=0,
        )
        result = json.loads(resp.choices[0].message.content)
        score    = result.get("score", "?")
        category = result.get("category", "?")
        summary  = result.get("summary", "")[:80]
        ok(f"Score: {score}/10  Category: {category}")
        ok(f"Summary: {summary}…")
        return True
    except Exception as exc:
        fail(f"OpenAI call failed: {exc}")
        return False


# ── 3. Telegram ───────────────────────────────────────────────────────────────

def test_telegram(token: str, channel: str) -> bool:
    section("Testing Telegram …")
    try:
        import requests
    except ImportError:
        fail("requests not installed. Run: pip install requests")
        return False

    # First verify the bot token is valid
    try:
        me = requests.get(f"https://api.telegram.org/bot{token}/getMe", timeout=10).json()
        if not me.get("ok"):
            fail(f"Invalid bot token: {me.get('description')}")
            return False
        bot_name = me["result"].get("username")
        ok(f"Bot verified: @{bot_name}")
    except Exception as exc:
        fail(f"Could not reach Telegram API: {exc}")
        return False

    # Send a test message to the channel
    text = (
        "🟢 <b>[Test] Newsfeed Bot</b>\n\n"
        "<b>Fed raises rates 50bps — highest in 20 years</b>\n\n"
        "📰 Bloomberg  |  🕐 2026-02-26 12:00 UTC\n\n"
        "📌 <b>Why it matters:</b>\n"
        "The Federal Reserve's aggressive rate hike signals a firm commitment to fighting "
        "inflation. Markets reacted sharply, with equities falling and bond yields spiking.\n\n"
        "✅ If you see this, Telegram alerts are working correctly.\n\n"
        '🔗 <a href="https://bloomberg.com">Read full article</a>'
    )
    payload = {
        "chat_id":    channel,
        "text":       text,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }
    try:
        resp = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json=payload,
            timeout=15,
        )
        data = resp.json()
        if data.get("ok"):
            ok(f"Test message posted to {channel}! Check the channel.")
            return True
        else:
            fail(f"Telegram error: {data.get('description')}")
            warn("Make sure the bot is added as an Admin to the channel.")
            return False
    except Exception as exc:
        fail(f"Telegram request failed: {exc}")
        return False


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Test newsfeed bot components.")
    parser.add_argument("--rss",      action="store_true", help="Test all RSS feeds")
    parser.add_argument("--openai",   metavar="KEY",       help="OpenAI API key to test")
    parser.add_argument("--telegram", action="store_true", help="Send a test Telegram message")
    parser.add_argument("--token",    metavar="TOKEN",     help="Telegram bot token from @BotFather")
    parser.add_argument("--channel",  metavar="CHANNEL",   help="Telegram channel (e.g. @mynewsfeed)")
    args = parser.parse_args()

    if not any([args.rss, args.openai, args.telegram]):
        print(__doc__)
        sys.exit(0)

    results: dict[str, bool] = {}

    if args.rss:
        results["RSS feeds"] = test_rss()

    if args.openai:
        results["OpenAI"] = test_openai(args.openai)

    if args.telegram:
        if not args.token or not args.channel:
            fail("--telegram requires both --token and --channel")
            sys.exit(1)
        results["Telegram"] = test_telegram(args.token, args.channel)

    section("─── Summary ───────────────────────────────")
    all_passed = True
    for name, passed in results.items():
        if passed:
            ok(name)
        else:
            fail(name)
            all_passed = False

    if all_passed:
        print(f"\n{GREEN}{BOLD}All tests passed!{RESET}")
        print("Next steps:")
        print("  cp .env.example .env   # fill in OPENAI_API_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_CHANNEL_ID")
        print("  mkdir -p data")
        print("  docker compose up -d\n")
    else:
        print(f"\n{RED}{BOLD}Some tests failed — see details above.{RESET}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
