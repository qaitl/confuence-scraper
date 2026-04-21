"""Centralized logging setup."""

import logging
from pathlib import Path
from typing import Optional

from src.config import settings


class ConfluenceLogger:
    """Centralized logger for the application."""

    _instance: Optional["ConfluenceLogger"] = None

    def __new__(cls) -> "ConfluenceLogger":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return

        self._initialized = True
        self.logger = logging.getLogger("confluence-poc")
        self.logger.setLevel(getattr(logging, settings.log_level.upper()))

        # Create exports and logs directories if needed
        settings.export_dir.mkdir(parents=True, exist_ok=True)
        settings.log_file.parent.mkdir(parents=True, exist_ok=True)

        # File handler
        file_handler = logging.FileHandler(settings.log_file)
        file_handler.setLevel(getattr(logging, settings.log_level.upper()))
        file_format = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        file_handler.setFormatter(file_format)
        self.logger.addHandler(file_handler)

        # Console handler (info and above)
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_format = logging.Formatter(
            "%(levelname)s: %(message)s",
        )
        console_handler.setFormatter(console_format)
        self.logger.addHandler(console_handler)

    def get_logger(self) -> logging.Logger:
        """Get the logger instance."""
        return self.logger


def get_logger(name: str = "confluence-poc") -> logging.Logger:
    """Get a logger with optional name."""
    confluence_logger = ConfluenceLogger()
    logger = confluence_logger.get_logger()
    return logging.getLogger(name) if name != "confluence-poc" else logger


# Initialize logger on import
logger = get_logger()
