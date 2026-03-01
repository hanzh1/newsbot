"""
Main orchestrator.

Loop:
  1. Fetch latest articles from top sources (newsfilter.io)
  2. Deduplicate against already-seen IDs (persisted to disk)
  3. Analyze each new article with OpenAI for significance score + summary
  4. Forward high-significance articles to Feishu
"""

import json
import logging
import os
import sys
import time

import schedule

from collector import fetch_latest_articles
from analyzer import analyze_article, is_significant
from notifier import send_alert
from config import POLL_INTERVAL_SECONDS, SEEN_IDS_PATH

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
    stream=sys.stdout,
)
logger = logging.getLogger("main")

# ── Seen-ID persistence ────────────────────────────────────────────────────────

MAX_SEEN_IDS = 10_000  # cap memory / file size


def _load_seen_ids() -> set[str]:
    os.makedirs(os.path.dirname(SEEN_IDS_PATH), exist_ok=True)
    if not os.path.exists(SEEN_IDS_PATH):
        return set()
    try:
        with open(SEEN_IDS_PATH) as f:
            return set(json.load(f))
    except Exception:
        return set()


def _save_seen_ids(seen: set[str]) -> None:
    # Keep only the most recent MAX_SEEN_IDS to bound file growth
    trimmed = list(seen)[-MAX_SEEN_IDS:]
    with open(SEEN_IDS_PATH, "w") as f:
        json.dump(trimmed, f)


seen_ids: set[str] = _load_seen_ids()

# ── Poll job ───────────────────────────────────────────────────────────────────


def poll() -> None:
    global seen_ids

    logger.info("Polling newsfilter.io …")
    articles = fetch_latest_articles()

    new_articles = [a for a in articles if a.get("id") not in seen_ids]
    logger.info("%d new articles (of %d fetched)", len(new_articles), len(articles))

    sent = 0
    for article in new_articles:
        article_id = article.get("id", "")
        seen_ids.add(article_id)

        analysis = analyze_article(article)
        if analysis is None:
            continue

        if is_significant(analysis):
            success = send_alert(article, analysis)
            if success:
                sent += 1
            # Brief pause to avoid hammering Feishu rate limits
            time.sleep(1)

    _save_seen_ids(seen_ids)
    logger.info("Poll complete — sent %d alerts.", sent)


# ── Entry point ────────────────────────────────────────────────────────────────


def main() -> None:
    logger.info(
        "Newsfeed bot starting. Poll interval: %ds, seen IDs loaded: %d",
        POLL_INTERVAL_SECONDS,
        len(seen_ids),
    )

    # Run once immediately on startup, then on schedule
    poll()

    schedule.every(POLL_INTERVAL_SECONDS).seconds.do(poll)

    while True:
        schedule.run_pending()
        time.sleep(10)


if __name__ == "__main__":
    main()
