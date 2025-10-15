from __future__ import annotations

import logging
from logging import Logger


def get_logger(name: str) -> Logger:
    """Return a configured logger with a concise format.

    This avoids duplicating logging setup everywhere and keeps
    log output consistent across modules.
    """

    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


if __name__ == "__main__":
    logger = get_logger(__name__)
    logger.info("Hello, World!")
