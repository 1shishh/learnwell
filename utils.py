import json
import os
import sys
import logging
from config import CONFIG_DIR, CONFIG_FILE

def setup_logging():
    os.makedirs(CONFIG_DIR, exist_ok=True)
    log_file_path = os.path.join(CONFIG_DIR, 'summary.log')
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file_path, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)

def save_config(config):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    try:
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"Error while saving config file: {e}")

def load_config():
    if not os.path.exists(CONFIG_DIR) or not os.path.exists(CONFIG_FILE):
        return {}
    try:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error while loading config file: {e}")
        return {}