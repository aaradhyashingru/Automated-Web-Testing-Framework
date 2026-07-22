import logging
import os
from datetime import datetime

class Logger:
    @staticmethod
    def get_logger(name="QA_Logger"):
        logger = logging.getLogger(name)
        if not logger.handlers:
            logger.setLevel(logging.INFO)
            
            # Create logs directory if not exists
            log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
            os.makedirs(log_dir, exist_ok=True)
            
            # File handler
            log_filename = datetime.now().strftime("automation_%Y_%m_%d_%H_%M_%S.log")
            log_path = os.path.join(log_dir, log_filename)
            file_handler = logging.FileHandler(log_path)
            
            # Console handler
            console_handler = logging.StreamHandler()
            
            # Formatting
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            file_handler.setFormatter(formatter)
            console_handler.setFormatter(formatter)
            
            logger.addHandler(file_handler)
            logger.addHandler(console_handler)
            
        return logger
