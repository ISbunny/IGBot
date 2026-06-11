from __future__ import annotations

from typing import Any

from googleapiclient.discovery import build
from yt_dlp import YoutubeDL


def search_short_video_ids(keyword: str, limit: int = 50, youtube_api_key: str | None = None) -> list[str]:
    if youtube_api_key:
        return _search_with_youtube_api(keyword, limit, youtube_api_key)
    return _search_with_ytdlp(keyword, limit)


def _search_with_youtube_api(keyword: str, limit: int, api_key: str) -> list[str]:
    youtube = build("youtube", "v3", developerKey=api_key)

    video_ids: list[str] = []
    next_page_token = None

    while len(video_ids) < limit:
        response = (
            youtube.search()
            .list(
                q=keyword,
                part="id,snippet",
                type="video",
                videoDuration="short",
                maxResults=min(50, limit - len(video_ids)),
                order="viewCount",
                pageToken=next_page_token,
            )
            .execute()
        )

        for item in response.get("items", []):
            video_id = item.get("id", {}).get("videoId")
            if video_id:
                video_ids.append(video_id)

        next_page_token = response.get("nextPageToken")
        if not next_page_token:
            break

    return video_ids[:limit]


def _search_with_ytdlp(keyword: str, limit: int) -> list[str]:
    search_query = f"ytsearch{limit}:{keyword} #shorts"
    ydl_opts: dict[str, Any] = {
        "quiet": True,
        "extract_flat": True,
        "skip_download": True,
    }

    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(search_query, download=False)

    entries = info.get("entries", []) if info else []
    video_ids = [entry.get("id") for entry in entries if entry and entry.get("id")]
    return video_ids[:limit]
