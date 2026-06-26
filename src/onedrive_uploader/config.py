import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

CLIENT_ID = os.getenv("CLIENT_ID")
ONEDRIVE_FOLDER_ID = os.getenv("ONEDRIVE_FOLDER_ID")

WATCH_DIR = Path(os.getenv("WATCH_DIR", "upload"))
PROCESSED_DIR = Path(os.getenv("PROCESSED_DIR", WATCH_DIR / "_enviados"))

CHUNK_SIZE_MB = int(os.getenv("CHUNK_SIZE_MB", "10"))
CHUNK_SIZE = CHUNK_SIZE_MB * 1024 * 1024
