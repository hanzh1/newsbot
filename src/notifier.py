"""Sends formatted news alerts to a Telegram Channel via Bot API."""

import logging
import requests
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHANNEL_ID

logger = logging.getLogger(__name__)

TELEGRAM_API = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"


def _score_emoji(score: int) -> str:
    if score >= 9:
        return "🔴"
    if score >= 8:
        return "🟠"
    return "🟡"


def _format_message(article: dict, analysis: dict) -> str:
    score    = analysis["score"]
    category = analysis["category"]
    summary  = analysis["summary"]
    title    = article.get("title", "No Title")
    url      = article.get("url", "")
    source   = article.get("source", {}).get("name", "Unknown")
    published = article.get("publishedAt", "")[:16].replace("T", " ")
    emoji    = _score_emoji(score)

    # Telegram supports HTML parse mode
    lines = [
        f"{emoji} <b>[{category}] Score: {score}/10</b>",
        f"",
        f"<b>{title}</b>",
        f"",
        f"📰 {source}  |  🕐 {published} UTC",
        f"",
        f"📌 <b>Why it matters:</b>",
        f"{summary}",
        f"",
        f'🔗 <a href="{url}">Read full article</a>',
    ]
    return "\n".join(lines)


def send_alert(article: dict, analysis: dict) -> bool:
    """Post a formatted alert to the Telegram channel. Returns True on success."""
    text = _format_message(article, analysis)
    payload = {
        "chat_id":    TELEGRAM_CHANNEL_ID,
        "text":       text,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }
    try:
        resp = requests.post(
            f"{TELEGRAM_API}/sendMessage",
            json=payload,
            timeout=15,
        )
        data = resp.json()
        if not data.get("ok"):
            logger.error("Telegram error: %s", data.get("description"))
            return False
        logger.info(
            "Telegram alert sent for '%s' (score=%d)",
            article.get("title", "")[:60],
            analysis["score"],
        )
        return True
    except requests.RequestException as exc:
        logger.error("Failed to send Telegram alert: %s", exc)
        return False
