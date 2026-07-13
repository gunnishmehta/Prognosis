import json
import logging
import sys
import time

logger = logging.getLogger("t2sql")
handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(logging.Formatter("%(message)s"))
logger.addHandler(handler)
logger.setLevel(logging.INFO)


def log_event(event: str, **fields):
    logger.info(json.dumps({"ts": time.time(), "event": event, **fields}, default=str))
