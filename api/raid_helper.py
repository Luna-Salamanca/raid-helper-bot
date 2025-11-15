import asyncio
from typing import Optional

from api.rate_limiter import request_get
from config.settings import API_KEY


def _get_events_in_timeframe_sync(server_id, api_key, start_time, end_time):
    """Fetch events from RAID Helper API within a time range."""
    url = f"https://raid-helper.dev/api/v3/servers/{server_id}/events"
    headers = {
        'Authorization': api_key,
        'StartTimeFilter': str(start_time),
        'EndTimeFilter': str(end_time),
        'IncludeSignUps': 'false',
    }
    try:
        resp = request_get(url, headers=headers)
        if resp is None:
            return None
        if resp.status_code == 200:
            return resp.json()
        print(f"Error {resp.status_code}: {resp.text}")
        return None
    except Exception as e:
        print(f"Error fetching events: {e}")
        return None


async def get_events_in_timeframe(server_id, api_key, start_time, end_time):
    """Async wrapper for fetching events."""
    return await asyncio.to_thread(_get_events_in_timeframe_sync, server_id, api_key, start_time, end_time)


def _get_event_details_sync(event_id):
    """Fetch detailed info for a specific event."""
    url = f"https://raid-helper.dev/api/v2/events/{event_id}"
    headers = {'Authorization': API_KEY} if API_KEY else None
    try:
        resp = request_get(url, headers=headers)
        if resp is None:
            return None
        if resp.status_code == 200:
            return resp.json()
        return None
    except Exception as e:
        print(f"Error fetching event details: {e}")
        return None


async def get_event_details(event_id):
    """Async wrapper for fetching event details."""
    return await asyncio.to_thread(_get_event_details_sync, event_id)


def _get_raidplan_data_sync(event_id):
    """Fetch raidplan data (attendance info) for an event."""
    url = f"https://raid-helper.dev/api/raidplan/{event_id}"
    headers = {'Authorization': API_KEY} if API_KEY else None
    try:
        resp = request_get(url, headers=headers)
        if resp is None:
            return None
        if resp.status_code == 200:
            return resp.json()
        return None
    except Exception as e:
        print(f"Error fetching raidplan: {e}")
        return None


async def get_raidplan_data(event_id):
    """Async wrapper for fetching raidplan data."""
    return await asyncio.to_thread(_get_raidplan_data_sync, event_id)