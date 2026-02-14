from __future__ import annotations

import logging
import os

from dotenv import load_dotenv

load_dotenv()

from bot.config import Config
from bot.db import Database
from bot.handlers import register

logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


def main() -> None:
    from telegram.ext import ApplicationBuilder

    cfg = Config.from_env()

    # Optional GCS sync
    on_write = None
    if cfg.gcs_bucket:
        from bot.gcs_sync import GcsSync

        gcs = GcsSync(cfg.gcs_bucket, cfg.db_path)
        gcs.download()
        on_write = gcs.upload

    db = Database(cfg.db_path, on_write=on_write)
    app = ApplicationBuilder().token(cfg.bot_token).build()
    register(app, db, cfg.allowed_user_ids, cfg.default_currency)

    if cfg.webhook_url:
        from urllib.parse import urlparse

        url_path = urlparse(cfg.webhook_url).path.lstrip("/")
        logger.info("Starting webhook on port %s, path /%s", cfg.port, url_path)
        app.run_webhook(
            listen="0.0.0.0",
            port=cfg.port,
            url_path=url_path,
            webhook_url=cfg.webhook_url,
            secret_token=cfg.webhook_secret,
        )
    elif os.environ.get("PORT"):
        # Cloud Run: serve health checks while waiting for WEBHOOK_URL
        logger.info("Waiting for WEBHOOK_URL — serving health checks on port %s", cfg.port)
        from http.server import HTTPServer, BaseHTTPRequestHandler

        class _HealthHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.end_headers()

            def log_message(self, *args):
                pass

        HTTPServer(("0.0.0.0", cfg.port), _HealthHandler).serve_forever()
    else:
        logger.info("Starting polling mode")
        app.run_polling()


if __name__ == "__main__":
    main()
