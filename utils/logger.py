import logging
import os
from logging.handlers import TimedRotatingFileHandler


class AppLogger:
    def __init__(self, name: str = "app", log_file: str = "logs/app.log"):
        os.makedirs(os.path.dirname(log_file), exist_ok=True)

        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False  # 🚫 prevents console logging

        if not self.logger.handlers:
            file_handler = TimedRotatingFileHandler(
                log_file,
                when="midnight",
                interval=1,
                backupCount=14,   # keep 2 weeks
                delay=True,
                encoding="utf-8"
            )

            formatter = logging.Formatter(
                "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S"
            )
            file_handler.setFormatter(formatter)

            self.logger.addHandler(file_handler)

    def get_logger(self):
        return self.logger


# Global app logger instance
logger = AppLogger().get_logger()
