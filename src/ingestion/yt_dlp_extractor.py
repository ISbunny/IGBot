from __future__ import annotations

import glob
from pathlib import Path
from typing import Any

from yt_dlp import YoutubeDL

from src.transcripts.cleaner import load_and_clean_transcript


def _find_subtitle_file(subtitles_dir: Path, video_id: str) -> Path | None:
    pattern = str(subtitles_dir / f"*{video_id}*.vtt")
    matches = glob.glob(pattern)
    if matches:
        return Path(matches[0])
    return None


def extract_video_payload(video_id: str, keyword: str, subtitles_dir: Path) -> dict:
    subtitles_dir.mkdir(parents=True, exist_ok=True)
    url = f"https://www.youtube.com/watch?v={video_id}"

    ydl_opts: dict[str, Any] = {
        "quiet": True,
        "skip_download": True,
        "writeautomaticsub": True,
        "writesubtitles": True,
        "subtitlesformat": "vtt",
        "subtitleslangs": ["en.*", "en"],
        "outtmpl": str(subtitles_dir / "%(title).120s [%(id)s].%(ext)s"),
        "noplaylist": True,
    }

    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)

    subtitle_path = _find_subtitle_file(subtitles_dir, video_id)
    transcript_text = ""

    if subtitle_path and subtitle_path.exists():
        transcript_text = load_and_clean_transcript(subtitle_path, max_words=150)

    return {
        "video_id": info.get("id", video_id),
        "keyword": keyword,
        "title": info.get("title") or "",
        "views": int(info.get("view_count") or 0),
        "likes": int(info.get("like_count") or 0),
        "comments": int(info.get("comment_count") or 0),
        "subscriber_count": int(info.get("channel_follower_count") or 0),
        "published_date": info.get("upload_date") or "",
        "duration": int(info.get("duration") or 0),
        "channel_id": info.get("channel_id") or "",
        "channel_name": info.get("channel") or "",
        "subtitle_path": str(subtitle_path) if subtitle_path else "",
        "transcript_text": transcript_text,
    }
