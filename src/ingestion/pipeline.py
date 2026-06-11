from __future__ import annotations

import logging

from src.db.mongo import MongoStore
from src.ingestion.youtube_search import search_short_video_ids
from src.ingestion.yt_dlp_extractor import extract_video_payload


logger = logging.getLogger(__name__)


def ingest_keyword(
    keyword: str,
    store: MongoStore,
    limit: int = 50,
    youtube_api_key: str | None = None,
    subtitles_dir=None,
) -> list[dict]:
    video_ids = search_short_video_ids(keyword=keyword, limit=limit, youtube_api_key=youtube_api_key)
    logger.info("Found %d videos for keyword '%s'", len(video_ids), keyword)

    payloads: list[dict] = []
    for idx, video_id in enumerate(video_ids, start=1):
        try:
            payload = extract_video_payload(video_id=video_id, keyword=keyword, subtitles_dir=subtitles_dir)
            payloads.append(payload)
            logger.info("[%d/%d] Ingested %s", idx, len(video_ids), video_id)
        except Exception as exc:
            logger.warning("Failed ingest for %s: %s", video_id, exc)

    changed = store.upsert_videos(payloads)
    logger.info("Upsert complete. Changed/inserted docs: %d", changed)

    return payloads
