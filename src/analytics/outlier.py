from __future__ import annotations

import logging

import pandas as pd


logger = logging.getLogger(__name__)


def build_outlier_dataframe(
    videos: list[dict],
    min_outlier_score: float = 5.0,
    max_subscriber_count: int = 50_000,
) -> pd.DataFrame:
    if not videos:
        return pd.DataFrame()

    df = pd.DataFrame(videos)
    df = df[df["subscriber_count"].fillna(0) > 0].copy()

    if df.empty:
        return df

    df["outlier_score"] = df["views"] / df["subscriber_count"]

    avg_score = df["outlier_score"].mean()
    median_score = df["outlier_score"].median()
    logger.info("Niche baseline - avg outlier score: %.3f | median: %.3f", avg_score, median_score)

    filtered = df[
        (df["outlier_score"] > min_outlier_score)
        & (df["subscriber_count"] < max_subscriber_count)
    ].copy()

    return filtered.sort_values("outlier_score", ascending=False)
