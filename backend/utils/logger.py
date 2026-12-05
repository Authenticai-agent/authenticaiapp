import logging
import sys
from datetime import datetime

def setup_logger(name: str = "authenticai", level: int = logging.INFO) -> logging.Logger:
    """Setup application logger"""
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Avoid duplicate handlers
    if logger.handlers:
        return logger
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    from utils.errors import RedactingFilter
    console_handler.addFilter(RedactingFilter())
    logger.addHandler(console_handler)
    
    return logger
