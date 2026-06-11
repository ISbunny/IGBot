from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    youtube_api_key: str | None
    mongodb_uri: str
    mongodb_db: str
    openai_api_key: str | None
    openai_model: str
    subtitles_dir: Path


    @staticmethod
    def from_env(subtitles_dir: str = "data/subtitles") -> "Settings":
        mongodb_uri = os.getenv("MONGODB_URI")
        mongodb_db = os.getenv("MONGODB_DB", "content_agent")

        if not mongodb_uri:
            raise ValueError("MONGODB_URI is required. Add it to your environment or .env file.")

        return Settings(
            youtube_api_key=os.getenv("YOUTUBE_API_KEY"),
            mongodb_uri=mongodb_uri,
            mongodb_db=mongodb_db,
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            openai_model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            subtitles_dir=Path(subtitles_dir),
        )
