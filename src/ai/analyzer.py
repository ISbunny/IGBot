from __future__ import annotations

import json

from openai import OpenAI


def _build_analysis_payload(outlier_docs: list[dict]) -> tuple[str, list[dict]]:
    transcript_items: list[dict] = []
    metadata_items: list[dict] = []

    for doc in outlier_docs:
        title = doc.get("title") or ""
        transcript_text = (doc.get("transcript_text") or "").strip()
        item = {
            "video_id": doc.get("video_id") or "",
            "title": title,
            "views": int(doc.get("views") or 0),
            "subscriber_count": int(doc.get("subscriber_count") or 0),
            "outlier_score": round(float(doc.get("outlier_score") or 0), 2),
            "channel_name": doc.get("channel_name") or "",
        }
        metadata_items.append(item)

        if transcript_text:
            transcript_items.append({**item, "transcript_text": transcript_text})

    if transcript_items:
        return "transcripts", transcript_items

    return "metadata", metadata_items


def build_trend_blueprint(outlier_docs: list[dict], api_key: str, model: str) -> str:
    client = OpenAI(api_key=api_key)
    analysis_mode, analysis_items = _build_analysis_payload(outlier_docs)

    if analysis_mode == "transcripts":
        system_prompt = (
            "You are an expert Instagram growth agent and viral growth engineer. "
            "Analyze viral short-form transcripts and produce an actionable structural blueprint."
        )
        user_prompt = (
            "Analyze these viral short-form video records. Identify: "
            "1) psychological hook used in the first 3 seconds, "
            "2) core problem or desire addressed, "
            "3) pacing strategy, "
            "4) repeatable structure for a new reel. "
            "Return concise JSON with keys: analysis_mode, hooks, problem_desire_patterns, "
            "pacing_patterns, reusable_blueprint.\n\n"
            + json.dumps(analysis_items, ensure_ascii=True, indent=2)
        )
    else:
        system_prompt = (
            "You are an expert Instagram growth agent and viral growth engineer. "
            "When transcripts are unavailable, infer winning short-form content patterns from titles, "
            "creator size, and viral performance metrics."
        )
        user_prompt = (
            "Transcripts are unavailable. Analyze these viral outlier video records using titles and performance data only. "
            "Identify: 1) the likely psychological hook angle, 2) the core desire/problem implied by the title, "
            "3) likely content format patterns, 4) 3 repeatable reel concepts we can recreate. "
            "Return concise JSON with keys: analysis_mode, title_hook_patterns, core_desire_patterns, "
            "format_patterns, reusable_blueprint, reel_concepts.\n\n"
            + json.dumps(analysis_items, ensure_ascii=True, indent=2)
        )

    response = client.responses.create(
        model=model,
        input=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )

    return response.output_text
