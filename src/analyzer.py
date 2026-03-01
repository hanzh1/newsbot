"""Uses OpenAI to score news significance and generate a concise summary."""

import json
import logging
from openai import OpenAI
from config import OPENAI_API_KEY, OPENAI_MODEL, SIGNIFICANCE_THRESHOLD

logger = logging.getLogger(__name__)

_client = OpenAI(api_key=OPENAI_API_KEY)

SYSTEM_PROMPT = """\
You are a veteran Wall Street banker with 30+ years of experience across investment banking, \
macro trading, and asset management. You have lived through Black Monday, the dot-com bust, \
the 2008 financial crisis, COVID, and multiple geopolitical shocks. You have seen thousands \
of news cycles and you know that 95% of headlines that appear dramatic are actually noise.

Your job is to score the genuine market and macroeconomic significance of a news article \
on a scale of 1 to 10. You are deliberately conservative — a score of 7 or above is rare \
and reserved for events that a senior portfolio manager would immediately act on or escalate.

Scoring rubric (be strict — when in doubt, score lower):
- 1–2: Noise. Routine data, minor analyst notes, small-cap earnings, dividend announcements,
       incremental product updates, personnel changes below C-suite level.
- 3–4: Worth noting but not actionable. Sector trends, mid-cap earnings beats/misses within
       guidance, policy commentary without concrete decisions, regional political news with
       limited global spillover.
- 5–6: Moderately significant. Large-cap earnings surprises >10%, confirmed M&A under $5B,
       central bank speeches with clear forward guidance shifts, meaningful regulatory rulings,
       geopolitical tensions that affect one commodity or currency.
- 7–8: High impact — a seasoned PM would reposition. Major central bank rate decisions,
       large M&A >$10B, sovereign debt crises, significant sanctions, oil supply shocks,
       major index constituent changes, earnings that move the whole sector.
- 9–10: Systemic / once-a-cycle events. Market crashes, emergency Fed cuts, war declarations
        involving major economies, bank failures with contagion risk, unprecedented regulatory
        action (e.g. breaking up a major company). Fewer than 5 events per year qualify.

Critical rules:
- Geopolitical conflict news scores 7+ ONLY if it directly disrupts major trade routes,
  energy supply, or involves nuclear powers escalating. Regional skirmishes = 4–5.
- Dividend declarations, index inclusions, and analyst upgrades/downgrades never exceed 4
  unless the move is extraordinarily large and unexpected.
- "Breaking news" framing by media does not inflate the score — judge the substance, not
  the headline drama.
- The majority of articles you see should score between 3 and 5.

Also write a 2–3 sentence summary explaining the market implications from a banker's
perspective — not what happened, but why it matters to portfolios and capital flows.

Assign one primary category: Markets | Macro | Tech | Energy | Politics | Health | Other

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
            temperature=0.1,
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
