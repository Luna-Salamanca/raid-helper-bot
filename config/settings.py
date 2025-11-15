import os
from dotenv import load_dotenv

# Load .env file if present
try:
    load_dotenv()
except Exception:
    pass

# Read secrets from environment
API_KEY = os.getenv('RAID_HELPER_API_KEY', '')
DISCORD_BOT_TOKEN = os.getenv('DISCORD_BOT_TOKEN', '')

# File paths
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_FILE = os.path.join(PROJECT_ROOT, 'config.json')
EVENT_CACHE_FILE = os.path.join(PROJECT_ROOT, 'event_cache.json')