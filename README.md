# Newsfeed Bot

Polls top financial & business news sources every 15 minutes via [newsfilter.io](https://newsfilter.io), scores each story's significance with OpenAI, and pushes high-impact alerts to you on **Feishu**.

## Architecture

```
newsfilter.io Query API
        │
        ▼
  collector.py          ← fetches latest articles from top sources
        │
        ▼
  analyzer.py           ← OpenAI scores significance (1–10) + writes summary
        │
   score >= threshold?
        │  YES
        ▼
  notifier.py           ← sends rich interactive card to Feishu webhook
```

## Sources monitored

Bloomberg, Reuters, WSJ, CNBC, FT, The Economist, BusinessWire, PR Newswire, Seeking Alpha, MarketWatch, Barron's, Fortune, Forbes, TechCrunch, NY Times.

## Setup

### 1. Copy env file and fill in your keys

```bash
cp .env.example .env
```

Edit `.env`:

| Variable | Where to get it |
|---|---|
| `NEWSFILTER_API_KEY` | [newsfilter.io/api-plans](https://newsfilter.io/api-plans) |
| `OPENAI_API_KEY` | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) |
| `FEISHU_WEBHOOK_URL` | Feishu group → Settings → Bots → Add Bot → Custom Bot |

### 2. Create the data directory

```bash
mkdir -p data
```

### 3. Run with Docker

```bash
docker compose up -d
```

Check logs:

```bash
docker compose logs -f
```

Stop:

```bash
docker compose down
```

### 4. Run locally (without Docker)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python src/main.py
```

## Configuration

All tuning options live in `.env`:

| Variable | Default | Description |
|---|---|---|
| `SIGNIFICANCE_THRESHOLD` | `7` | Minimum score (1–10) to trigger a Feishu alert |
| `LOOKBACK_WINDOW` | `15m` | Newsfilter time window per poll |
| `POLL_INTERVAL_SECONDS` | `900` | Seconds between polls |
| `FETCH_SIZE` | `50` | Articles fetched per poll (max 50) |
| `OPENAI_MODEL` | `gpt-4o-mini` | Any chat model; `gpt-4o` for higher accuracy |

## Feishu alert format

Each alert is sent as an **interactive card** showing:
- Significance score (🟡 7, 🟠 8, 🔴 9–10) and category
- Headline, source, publish time, ticker symbols
- AI-generated "why it matters" summary
- Button to open the full article

## Significance scoring rubric

| Score | Meaning |
|---|---|
| 1–3 | Routine (minor updates, small earnings misses) |
| 4–6 | Moderate (sector trends, mid-cap moves) |
| 7–8 | High impact (central bank decisions, major M&A) |
| 9–10 | Market-moving / breaking news |
