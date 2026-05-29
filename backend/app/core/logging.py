import logging
import sys
from logging.handlers import RotatingFileHandler
import os

def setup_logging():
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Ensure logs folder exists
    os.makedirs("logs", exist_ok=True)
    
    # Root logger configuration
    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        handlers=[
            logging.StreamHandler(sys.stdout),
            RotatingFileHandler("logs/agrosense.log", maxBytes=10485760, backupCount=5)
        ]
    )
    
    logger = logging.getLogger("agrosense")
    logger.info("Logging system initialized.")

logger = logging.getLogger("agrosense")
