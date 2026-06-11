from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.ai.analyzer import build_trend_blueprint
from src.ai.script_generator import generate_reel_scripts
from src.analytics.outlier import build_outlier_dataframe
from src.config import Settings
from src.db.mongo import MongoStore
from src.ingestion.pipeline import ingest_keyword


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)


def cmd_ingest(args: argparse.Namespace) -> None:
    settings = Settings.from_env(subtitles_dir=args.subtitles_dir)
    store = MongoStore(settings.mongodb_uri, settings.mongodb_db)

    payloads = ingest_keyword(
        keyword=args.keyword,
        store=store,
        limit=args.limit,
        youtube_api_key=settings.youtube_api_key,
        subtitles_dir=settings.subtitles_dir,
    )

    print(f"Ingested payload count: {len(payloads)}")


def cmd_outliers(args: argparse.Namespace) -> None:
    settings = Settings.from_env()
    store = MongoStore(settings.mongodb_uri, settings.mongodb_db)

    docs = store.get_videos_by_keyword(args.keyword)
    df = build_outlier_dataframe(
        videos=docs,
        min_outlier_score=args.min_outlier_score,
        max_subscriber_count=args.max_subscriber_count,
    )

    if df.empty:
        print("No outliers found with current filter.")
        return

    columns = [
        "video_id",
        "title",
        "views",
        "subscriber_count",
        "outlier_score",
        "subtitle_path",
    ]
    printable = df[columns].head(args.limit)
    print(printable.to_string(index=False))


def cmd_blueprint(args: argparse.Namespace) -> None:
    settings = Settings.from_env()
    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY is required for blueprint generation.")

    store = MongoStore(settings.mongodb_uri, settings.mongodb_db)
    outliers = store.get_top_outliers(
        keyword=args.keyword,
        min_outlier_score=args.min_outlier_score,
        max_subscriber_count=args.max_subscriber_count,
        limit=args.top_k,
    )

    if not outliers:
        raise ValueError("No outlier videos available for the selected filters.")

    blueprint = build_trend_blueprint(outliers, settings.openai_api_key, settings.openai_model)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(blueprint, encoding="utf-8")

    print(f"Blueprint saved: {output_path}")


def cmd_scripts(args: argparse.Namespace) -> None:
    settings = Settings.from_env()
    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY is required for script generation.")

    blueprint_path = Path(args.blueprint)
    if not blueprint_path.exists():
        raise FileNotFoundError(f"Blueprint file not found: {blueprint_path}")

    blueprint_text = blueprint_path.read_text(encoding="utf-8")
    scripts = generate_reel_scripts(blueprint_text, settings.openai_api_key, settings.openai_model)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(scripts, encoding="utf-8")

    print(f"Scripts saved: {output_path}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="IGbot Content Agent Pipeline")
    subparsers = parser.add_subparsers(required=True)

    ingest_parser = subparsers.add_parser("ingest", help="Search + extract + store Shorts metadata and transcripts")
    ingest_parser.add_argument("--keyword", required=True)
    ingest_parser.add_argument("--limit", type=int, default=50)
    ingest_parser.add_argument("--subtitles-dir", default="data/subtitles")
    ingest_parser.set_defaults(func=cmd_ingest)

    outlier_parser = subparsers.add_parser("outliers", help="Filter and print viral outliers")
    outlier_parser.add_argument("--keyword", required=True)
    outlier_parser.add_argument("--min-outlier-score", type=float, default=5.0)
    outlier_parser.add_argument("--max-subscriber-count", type=int, default=50_000)
    outlier_parser.add_argument("--limit", type=int, default=25)
    outlier_parser.set_defaults(func=cmd_outliers)

    blueprint_parser = subparsers.add_parser("blueprint", help="Generate LLM trend blueprint from top outliers")
    blueprint_parser.add_argument("--keyword", required=True)
    blueprint_parser.add_argument("--top-k", type=int, default=5)
    blueprint_parser.add_argument("--min-outlier-score", type=float, default=5.0)
    blueprint_parser.add_argument("--max-subscriber-count", type=int, default=50_000)
    blueprint_parser.add_argument("--output", default="data/blueprint.md")
    blueprint_parser.set_defaults(func=cmd_blueprint)

    script_parser = subparsers.add_parser("scripts", help="Generate reel scripts from blueprint")
    script_parser.add_argument("--blueprint", default="data/blueprint.md")
    script_parser.add_argument("--output", default="data/reel_scripts.md")
    script_parser.set_defaults(func=cmd_scripts)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
