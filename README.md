# IGbot - Viral Shorts Intelligence Pipeline

A Python pipeline that ingests YouTube Shorts metadata and subtitles for a niche keyword, stores data in MongoDB, filters viral outliers, and generates content blueprints/scripts with an LLM.

## Features

- Search top Shorts by keyword (target: 50 videos)
- Extract metadata with `yt-dlp`:
  - views, likes, comments, upload date, duration, creator subscriber count
- Download subtitle files (`.vtt`) where available
- Clean transcript text for hook-focused analysis (first 150 words)
- Upsert into MongoDB with duplicate-safe `video_id` unique index
- Compute outlier score: `views / subscriber_count`
- Generate trend blueprint and 3 reel scripts via OpenAI API

## Setup

1. Create virtual environment and install requirements:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Configure environment:

```bash
cp .env.example .env
```

Fill in:
- `MONGODB_URI`
- `MONGODB_DB`
- `YOUTUBE_API_KEY` (recommended, optional fallback exists)
- `OPENAI_API_KEY` (required for Sprint 3 commands)

## Run

Ingest top Shorts:

```bash
python -m src.main ingest --keyword "AI coding" --limit 50
```

Print outlier videos:

```bash
python -m src.main outliers --keyword "AI coding" --min-outlier-score 5 --max-subscriber-count 50000
```

Generate blueprint from top 5 outlier transcripts:

```bash
python -m src.main blueprint --keyword "AI coding" --top-k 5 --output data/blueprint.md
```

Generate 3 reel scripts from blueprint:

```bash
python -m src.main scripts --blueprint data/blueprint.md --output data/reel_scripts.md
```

## Flask UI

Start the web interface:

```bash
python -m src.web.app
```

Then open:

```text
http://127.0.0.1:5000
```

UI supports:
- Ingest by keyword and limit
- Outlier table filtering
- Blueprint generation
- Script generation
- File viewer for generated outputs

## Data Model (MongoDB: `videos`)

Primary unique key:
- `video_id`

Core fields:
- `title`
- `views`
- `likes`
- `comments`
- `subscriber_count`
- `published_date`
- `duration`
- `transcript_text`
- `subtitle_path`
- `keyword`

## Notes

- Subtitle availability depends on whether captions/auto-captions exist for that video.
- Running ingest multiple times updates metrics for existing `video_id` entries (upsert behavior).
