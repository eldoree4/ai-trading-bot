import logging
import sys
from pathlib import Path


class StructuredLogger:
    def __init__(self, name: str = "AITradingBot"):
        Path("logs").mkdir(exist_ok=True)
        self.logger = logging.getLogger(name)

        if self.logger.handlers:
            return

        self.logger.setLevel(logging.INFO)
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(filename)s:%(lineno)d | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        all_handler = logging.FileHandler(f"logs/{name}_all.log", encoding="utf-8")
        all_handler.setLevel(logging.DEBUG)
        all_handler.setFormatter(formatter)

        error_handler = logging.FileHandler(f"logs/{name}_errors.log", encoding="utf-8")
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(formatter)

        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)

        self.logger.addHandler(all_handler)
        self.logger.addHandler(error_handler)
        self.logger.addHandler(console_handler)
        self.logger.propagate = False

    def get_logger(self) -> logging.Logger:
        return self.logger
