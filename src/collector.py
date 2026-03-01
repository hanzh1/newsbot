"""
Fetches recent articles by parsing RSS feeds from major news sources.
No API key required — all feeds are publicly available.
"""

import hashlib
import logging
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import feedparser
import requests

from config import RSS_FEEDS, LOOKBACK_SECONDS, FETCH_TIMEOUT

logger = logging.getLogger(__name__)

# Pretend to be a browser so feeds don't reject the bot
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/xml, text/xml, */*",
}


def _parse_date(entry) -> datetime | None:
    """Return a timezone-aware datetime from an RSS entry, or None."""
    for attr in ("published", "updated"):
        raw = entry.get(attr)
        if raw:
            try:
                return parsedate_to_datetime(raw)
            except Exception:
                pass
    # feedparser also populates *_parsed tuples
    for attr in ("published_parsed", "updated_parsed"):
        parsed = entry.get(attr)
        if parsed:
            try:
                return datetime(*parsed[:6], tzinfo=timezone.utc)
            except Exception:
                pass
    return None


def _make_id(entry, source_name: str) -> str:
    """Stable unique ID: prefer entry id/link, fallback to title hash."""
    raw = entry.get("id") or entry.get("link") or (source_name + entry.get("title", ""))
    return hashlib.md5(raw.encode()).hexdigest()


def _fetch_feed(source: dict) -> list[dict]:
    """Download and parse one RSS feed, return normalised article dicts."""
    name = source["name"]
    url = source["url"]
    articles = []

    try:
        resp = requests.get(url, headers=_HEADERS, timeout=FETCH_TIMEOUT)
        resp.raise_for_status()
        feed = feedparser.parse(resp.content)
    except Exception as exc:
        logger.warning("Failed to fetch feed '%s': %s", name, exc)
        return []

    now = datetime.now(timezone.utc)
    cutoff = now.timestamp() - LOOKBACK_SECONDS

    for entry in feed.entries:
        pub = _parse_date(entry)
        # If we can't determine the date, include the article anyway
        if pub and pub.timestamp() < cutoff:
            continue

        title = entry.get("title", "").strip()
        link = entry.get("link", "")
        description = (
            entry.get("summary", "")
            or entry.get("description", "")
        ).strip()

        # Strip HTML tags from description (feedparser sometimes leaves them)
        import re
        description = re.sub(r"<[^>]+>", "", description).strip()

        articles.append(
            {
                "id": _make_id(entry, name),
                "title": title,
                "description": description[:600],  # cap length
                "url": link,
                "publishedAt": pub.strftime("%Y-%m-%dT%H:%M:%SZ") if pub else "",
                "source": {"id": source.get("id", name.lower()), "name": name},
                "symbols": [],      # RSS doesn't carry tickers; AI will infer
                "imageUrl": "",
            }
        )

    logger.info("Feed '%s': %d recent articles", name, len(articles))
    return articles


def fetch_latest_articles() -> list[dict]:
    """Fetch and merge articles from all configured RSS feeds."""
    all_articles: list[dict] = []
    seen: set[str] = set()

    for source in RSS_FEEDS:
        feed_articles = _fetch_feed(source)
        for a in feed_articles:
            if a["id"] not in seen:
                seen.add(a["id"])
                all_articles.append(a)
        # Small pause to be polite to servers
        time.sleep(0.3)

    # Sort newest first
    all_articles.sort(key=lambda a: a.get("publishedAt", ""), reverse=True)
    logger.info("Total unique articles across all feeds: %d", len(all_articles))
    return all_articles
