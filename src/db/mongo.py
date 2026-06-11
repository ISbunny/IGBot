from __future__ import annotations

from datetime import datetime
from typing import Iterable

from pymongo import MongoClient, UpdateOne
from pymongo.collection import Collection


class MongoStore:
    def __init__(self, uri: str, db_name: str) -> None:
        self.client = MongoClient(uri)
        self.db = self.client[db_name]
        self.videos: Collection = self.db["videos"]
        self.ensure_indexes()

    def ensure_indexes(self) -> None:
        self.videos.create_index("video_id", unique=True)
        self.videos.create_index("keyword")
        self.videos.create_index("published_date")

    def upsert_videos(self, docs: Iterable[dict]) -> int:
        operations: list[UpdateOne] = []
        now = datetime.utcnow()

        for doc in docs:
            video_id = doc["video_id"]
            doc["updated_at"] = now
            operations.append(
                UpdateOne(
                    {"video_id": video_id},
                    {
                        "$set": doc,
                        "$setOnInsert": {"created_at": now},
                    },
                    upsert=True,
                )
            )

        if not operations:
            return 0

        result = self.videos.bulk_write(operations, ordered=False)
        return result.upserted_count + result.modified_count

    def get_videos_by_keyword(self, keyword: str) -> list[dict]:
        return list(self.videos.find({"keyword": keyword}, {"_id": 0}))

    def get_top_outliers(
        self,
        keyword: str,
        min_outlier_score: float = 5.0,
        max_subscriber_count: int = 50_000,
        limit: int = 5,
    ) -> list[dict]:
        pipeline = [
            {"$match": {"keyword": keyword, "subscriber_count": {"$gt": 0, "$lt": max_subscriber_count}}},
            {
                "$addFields": {
                    "outlier_score": {
                        "$divide": ["$views", "$subscriber_count"]
                    }
                }
            },
            {"$match": {"outlier_score": {"$gt": min_outlier_score}}},
            {"$sort": {"outlier_score": -1}},
            {"$limit": limit},
            {"$project": {"_id": 0}},
        ]
        return list(self.videos.aggregate(pipeline))
