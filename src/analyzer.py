"""Uses OpenAI to score news significance and generate a concise summary."""

import json
import logging
from openai import OpenAI
from config import OPENAI_API_KEY, OPENAI_MODEL, SIGNIFICANCE_THRESHOLD

logger = logging.getLogger(__name__)

_client = OpenAI(api_key=OPENAI_API_KEY)

SYSTEM_PROMPT = """\
You are a senior financial and geopolitical news analyst.
Given a news article headline and description, you must:
1. Score its significance from 1 to 10, where:
   - 1–3: routine / low-impact (earnings estimates, minor personnel changes)
   - 4–6: moderate interest (sector-level trends, mid-cap earnings beats)
   - 7–8: high impact (major central bank decisions, large M&A, geopolitical escalation)
   - 9–10: market-moving / breaking (crash, war declaration, Fed emergency cut)
2. Write a 2–3 sentence English summary explaining WHY it is significant.
3. Assign one primary category: Markets | Macro | Tech | Energy | Politics | Health | Other

Respond ONLY with valid JSON in this exact shape:
{
  "score": <integer 1-10>,
  "category": "<string>",
  "summary": "<string>"
}
"""


def analyze_article(article: dict) -> dict | None:
    """
    Returns a dict with keys: score, category, summary.
    Returns None if the API call fails.
    """
    title = article.get("title", "")
    description = article.get("description", "")
    source = article.get("source", {}).get("name", "Unknown")
    symbols = ", ".join(article.get("symbols", [])) or "N/A"

    user_message = (
        f"Source: {source}\n"
        f"Tickers: {symbols}\n"
        f"Headline: {title}\n"
        f"Description: {description}"
    )

    try:
        response = _client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            temperature=0.2,
            max_tokens=300,
            response_format={"type": "json_object"},
        )
        raw = response.choices[0].message.content
        result = json.loads(raw)

        score = int(result.get("score", 0))
        category = result.get("category", "Other")
        summary = result.get("summary", "")

        logger.debug(
            "Article '%s' scored %d (%s)", title[:60], score, category
        )
        return {"score": score, "category": category, "summary": summary}

    except Exception as exc:
        logger.error("OpenAI analysis failed for '%s': %s", title[:60], exc)
        return None


def is_significant(analysis: dict) -> bool:
    return analysis.get("score", 0) >= SIGNIFICANCE_THRESHOLD
