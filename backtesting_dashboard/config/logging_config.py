import logging
import os
from datetime import datetime


def setup_logging(log_level=logging.INFO, log_file: str = None):
    """Configure structured logging for the application."""
    # Create logs directory if needed
    if log_file:
        log_dir = os.path.dirname(log_file)
        os.makedirs(log_dir, exist_ok=True)
    
    # Configure format
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(module)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # File handler
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    
    return root_logger


# Initialize logging on import
if not logging.getLogger().handlers:
    setup_logging(
        log_level=logging.INFO,
        log_file=f"logs/research_{datetime.now().strftime('%Y%m%d')}.log"
    )
