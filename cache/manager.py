import json
from config.settings import EVENT_CACHE_FILE

# Global cache loaded at startup
event_cache = {}


def load_event_cache():
    """Load event cache from file."""
    global event_cache
    try:
        with open(EVENT_CACHE_FILE, 'r') as f:
            event_cache = json.load(f)
    except FileNotFoundError:
        event_cache = {}
    return event_cache


def save_event_cache(cache=None):
    """Save event cache to file."""
    global event_cache
    if cache is not None:
        event_cache = cache
    with open(EVENT_CACHE_FILE, 'w') as f:
        json.dump(event_cache, f, indent=4)


def cleanup_cache():
    """Remove legacy truthy entries from cache."""
    global event_cache
    removed = False
    for event_id, tag in list(event_cache.items()):
        if tag in ('true', True, ''):
            del event_cache[event_id]
            removed = True
    if removed:
        save_event_cache()


# Initialize cache on import
load_event_cache()
cleanup_cache()


def get_cache():
    """Get the global event cache dict."""
    global event_cache
    return event_cache


def set_cache_entry(event_id: str, tag: str):
    """Set a cache entry."""
    global event_cache
    event_cache[event_id] = tag
    save_event_cache()