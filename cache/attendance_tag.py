from typing import Optional, Set

from api.raid_helper import get_event_details
from cache.manager import get_cache, set_cache_entry


async def get_event_attendance_tag(
    event_id: str,
    use_cache_read: bool = True,
    cache_only_if_in: Optional[Set[str]] = None,
) -> Optional[str]:
    """
    Get the attendance tag for an event.
    
    Args:
        event_id: Event ID to look up
        use_cache_read: Whether to check cache first
        cache_only_if_in: Only return/cache if tag is in this set
    
    Returns:
        The attendance tag string, or None
    """
    cache = get_cache()
    
    # Try cache first
    if use_cache_read and event_id in cache:
        cached = cache[event_id]
        if isinstance(cached, str) and cached:
            if cache_only_if_in is None or cached in cache_only_if_in:
                return cached
            return None

    # Fetch from API
    event_details = await get_event_details(event_id)
    if not event_details:
        return None

    advanced_settings = event_details.get('advancedSettings', {})
    raw = advanced_settings.get('attendance', '')

    # Parse the attendance value
    if raw is True or raw == 'true':
        tag = None
    else:
        tag = str(raw).strip() if raw else None
        if tag == '':
            tag = None

    # Cache if appropriate
    if tag and (cache_only_if_in is None or tag in cache_only_if_in):
        set_cache_entry(event_id, tag)

    # Filter by cache_only_if_in if specified
    if cache_only_if_in is not None:
        return tag if (tag in cache_only_if_in) else None

    return tag