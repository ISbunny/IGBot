from __future__ import annotations

from pathlib import Path

from flask import Flask, flash, redirect, render_template, request, url_for

from src.ai.analyzer import build_trend_blueprint
from src.ai.script_generator import generate_reel_scripts
from src.analytics.outlier import build_outlier_dataframe
from src.config import Settings
from src.db.mongo import MongoStore
from src.ingestion.pipeline import ingest_keyword


def create_app() -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config["SECRET_KEY"] = "dev-secret-key-change-in-production"

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.post("/ingest")
    def ingest():
        keyword = request.form.get("keyword", "").strip()
        limit = int(request.form.get("limit", 50))

        if not keyword:
            flash("Keyword is required.", "error")
            return redirect(url_for("index"))

        try:
            settings = Settings.from_env()
            store = MongoStore(settings.mongodb_uri, settings.mongodb_db)
            payloads = ingest_keyword(
                keyword=keyword,
                store=store,
                limit=limit,
                youtube_api_key=settings.youtube_api_key,
                subtitles_dir=settings.subtitles_dir,
            )
            flash(f"Ingest complete: {len(payloads)} videos processed.", "success")
        except Exception as exc:
            flash(f"Ingest failed: {exc}", "error")

        return redirect(url_for("index", keyword=keyword))

    @app.get("/outliers")
    def outliers():
        keyword = request.args.get("keyword", "").strip()
        min_outlier_score = float(request.args.get("min_outlier_score", 5.0))
        max_subscriber_count = int(request.args.get("max_subscriber_count", 50_000))
        limit = int(request.args.get("limit", 25))

        rows: list[dict] = []
        if keyword:
            try:
                settings = Settings.from_env()
                store = MongoStore(settings.mongodb_uri, settings.mongodb_db)
                docs = store.get_videos_by_keyword(keyword)
                df = build_outlier_dataframe(
                    videos=docs,
                    min_outlier_score=min_outlier_score,
                    max_subscriber_count=max_subscriber_count,
                )
                if not df.empty:
                    columns = [
                        "video_id",
                        "title",
                        "views",
                        "subscriber_count",
                        "outlier_score",
                        "subtitle_path",
                    ]
                    rows = df[columns].head(limit).to_dict(orient="records")
            except Exception as exc:
                flash(f"Outlier query failed: {exc}", "error")

        return render_template(
            "outliers.html",
            keyword=keyword,
            rows=rows,
            min_outlier_score=min_outlier_score,
            max_subscriber_count=max_subscriber_count,
            limit=limit,
        )

    @app.post("/blueprint")
    def blueprint():
        keyword = request.form.get("keyword", "").strip()
        top_k = int(request.form.get("top_k", 5))
        min_outlier_score = float(request.form.get("min_outlier_score", 5.0))
        max_subscriber_count = int(request.form.get("max_subscriber_count", 50_000))
        output = request.form.get("output", "data/blueprint.md").strip()

        if not keyword:
            flash("Keyword is required for blueprint generation.", "error")
            return redirect(url_for("index"))

        try:
            settings = Settings.from_env()
            if not settings.openai_api_key:
                raise ValueError("OPENAI_API_KEY is required")

            store = MongoStore(settings.mongodb_uri, settings.mongodb_db)
            outliers_docs = store.get_top_outliers(
                keyword=keyword,
                min_outlier_score=min_outlier_score,
                max_subscriber_count=max_subscriber_count,
                limit=top_k,
            )

            if not outliers_docs:
                raise ValueError("No outlier videos available for the selected filters.")

            transcript_count = sum(1 for doc in outliers_docs if (doc.get("transcript_text") or "").strip())
            blueprint_text = build_trend_blueprint(outliers_docs, settings.openai_api_key, settings.openai_model)

            output_path = Path(output)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(blueprint_text, encoding="utf-8")

            if transcript_count:
                flash(f"Blueprint generated from {transcript_count} transcript-backed outliers: {output_path}", "success")
            else:
                flash(f"Blueprint generated from title/performance fallback analysis: {output_path}", "success")
        except Exception as exc:
            flash(f"Blueprint failed: {exc}", "error")

        return redirect(url_for("index", keyword=keyword))

    @app.post("/scripts")
    def scripts():
        blueprint = request.form.get("blueprint", "data/blueprint.md").strip()
        output = request.form.get("output", "data/reel_scripts.md").strip()

        try:
            settings = Settings.from_env()
            if not settings.openai_api_key:
                raise ValueError("OPENAI_API_KEY is required")

            blueprint_path = Path(blueprint)
            if not blueprint_path.exists():
                raise FileNotFoundError(f"Blueprint file not found: {blueprint_path}")

            blueprint_text = blueprint_path.read_text(encoding="utf-8")
            scripts_text = generate_reel_scripts(blueprint_text, settings.openai_api_key, settings.openai_model)

            output_path = Path(output)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(scripts_text, encoding="utf-8")

            flash(f"Scripts generated: {output_path}", "success")
        except Exception as exc:
            flash(f"Script generation failed: {exc}", "error")

        return redirect(url_for("index"))

    @app.get("/view")
    def view_file():
        path = request.args.get("path", "").strip()
        content = ""
        error = ""

        if path:
            file_path = Path(path)
            try:
                content = file_path.read_text(encoding="utf-8")
            except Exception as exc:
                error = str(exc)

        return render_template("viewer.html", path=path, content=content, error=error)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
