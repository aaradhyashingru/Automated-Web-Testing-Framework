import logging
import os
import sys
from datetime import datetime


class Logger:
    _file_handler = None

    @classmethod
    def _get_file_handler(cls):
        if cls._file_handler is None:
            log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
            os.makedirs(log_dir, exist_ok=True)

            worker_id = os.environ.get("PYTEST_XDIST_WORKER")
            suffix = f"_{worker_id}" if worker_id else ""
            log_filename = datetime.now().strftime(f"automation_%Y_%m_%d_%H_%M_%S{suffix}.log")
            log_path = os.path.join(log_dir, log_filename)

            formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
            cls._file_handler = logging.FileHandler(log_path, encoding="utf-8")
            cls._file_handler.setFormatter(formatter)
        return cls._file_handler

    @staticmethod
    def get_logger(name="QA_Logger"):
        logger = logging.getLogger(name)
        if not logger.handlers:
            logger.setLevel(logging.INFO)
            logger.addHandler(Logger._get_file_handler())

            if "pytest" not in sys.modules:
                formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
                console_handler = logging.StreamHandler()
                console_handler.setFormatter(formatter)
                logger.addHandler(console_handler)

        return logger
