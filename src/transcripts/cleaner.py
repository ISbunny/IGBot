import re
from pathlib import Path


TIMESTAMP_PATTERN = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?(?:\.\d{1,3})?\b")
NOISE_PATTERN = re.compile(r"\[(music|applause|laughter|cheering|noise|silence).*?\]", re.IGNORECASE)
VTT_TAG_PATTERN = re.compile(r"<[^>]+>")
ARROW_PATTERN = re.compile(r"-->.*")


def clean_transcript_text(raw_text: str, max_words: int = 150) -> str:
    lines = []

    for line in raw_text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.upper() == "WEBVTT":
            continue
        if ARROW_PATTERN.search(line):
            continue
        if line.isdigit():
            continue

        line = NOISE_PATTERN.sub("", line)
        line = VTT_TAG_PATTERN.sub("", line)
        line = TIMESTAMP_PATTERN.sub("", line)
        line = re.sub(r"\s+", " ", line).strip()

        if line:
            lines.append(line)

    merged = " ".join(lines)
    words = merged.split()
    if len(words) > max_words:
        words = words[:max_words]
    return " ".join(words)


def load_and_clean_transcript(path: Path, max_words: int = 150) -> str:
    raw = path.read_text(encoding="utf-8", errors="ignore")
    return clean_transcript_text(raw, max_words=max_words)
