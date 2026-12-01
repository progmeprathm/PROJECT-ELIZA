"""
ELIZA Studio Launcher Script.
Boots the consolidated FastAPI + WebSocket + Studio SPA backend server.
"""

import logging
import os
import sys
import uvicorn

from ecos.paths import get_logs_dir


def _configure_logging() -> None:
    log_file = get_logs_dir() / "eliza_studio.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def main() -> None:
    _configure_logging()
    port = int(os.environ.get("ELIZA_PORT", "8001"))
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass

    host = os.environ.get("ELIZA_HOST", "127.0.0.1")
    logging.info("Starting E.L.I.Z.A. Studio on http://%s:%s", host, port)
    uvicorn.run("ecos.api.main:app", host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
