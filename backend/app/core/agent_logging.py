"""Optional rotating agent-only log; excludes prompts and secrets."""
import logging
import os
from pathlib import Path
from logging.handlers import RotatingFileHandler


def configure_agent_logging():
    logger = logging.getLogger('app.services.agent_service')
    logger.setLevel(os.getenv('AGENT_LOG_LEVEL', 'INFO').upper())
    target = os.getenv('AGENT_LOG_FILE')
    if not target:
        return
    path = Path(target).expanduser().resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    if any(isinstance(h, RotatingFileHandler) and h.baseFilename == str(path) for h in logger.handlers):
        return
    handler = RotatingFileHandler(path, maxBytes=2_000_000, backupCount=3, encoding='utf-8')
    handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
    logger.addHandler(handler)
