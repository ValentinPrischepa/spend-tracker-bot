from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    bot_token: str
    allowed_user_ids: frozenset[int]
    db_path: str
    default_currency: str
    webhook_url: str | None
    webhook_secret: str | None
    port: int
    gcs_bucket: str | None

    @classmethod
    def from_env(cls) -> Config:
        bot_token = os.environ["BOT_TOKEN"]
        raw_ids = os.environ["ALLOWED_USER_IDS"]
        allowed_user_ids = frozenset(
            int(uid.strip()) for uid in raw_ids.split(",") if uid.strip()
        )
        return cls(
            bot_token=bot_token,
            allowed_user_ids=allowed_user_ids,
            db_path=os.environ.get("DB_PATH", "expenses.db"),
            default_currency=os.environ.get("DEFAULT_CURRENCY", "EUR"),
            webhook_url=os.environ.get("WEBHOOK_URL"),
            webhook_secret=os.environ.get("WEBHOOK_SECRET"),
            port=int(os.environ.get("PORT", "8080")),
            gcs_bucket=os.environ.get("GCS_BUCKET"),
        )
