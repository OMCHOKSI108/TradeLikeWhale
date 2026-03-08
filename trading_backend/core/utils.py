import logging
import sys
from datetime import datetime

def setup_logging(name="trading_bot", level=logging.INFO):
    """
    Setup centralized logging configuration.
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Check if handlers already exist to avoid duplicates
    if not logger.handlers:
        # Console Handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
    return logger

class ProgressLogger:
    """
    Helper class to log progress to both console and a list for reports.
    Similar to the original log_progress function but cleaner.
    """
    def __init__(self, logger=None):
        self.logs = []
        self.logger = logger or setup_logging()

    def log(self, message, level=logging.INFO):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_msg = f"[{timestamp}] {message}"
        self.logs.append(log_msg)
        
        if level == logging.INFO:
            self.logger.info(message)
        elif level == logging.WARNING:
            self.logger.warning(message)
        elif level == logging.ERROR:
            self.logger.error(message)
    
    def get_logs(self):
        return self.logs
