import time
import re
from collections import deque
from typing import Optional

from api.http_client import get_session
from config.constants import RATE_LIMIT_WINDOW, SAFE_REQUESTS_PER_WINDOW, MAX_RETRIES, BACKOFF_MULTIPLIER, HTTP_TIMEOUT

REQUEST_TIMESTAMPS = deque()


def _respect_token_bucket():
    """Enforce rate limiting using token bucket algorithm."""
    now = time.time()
    # Drop old timestamps outside the window
    while REQUEST_TIMESTAMPS and now - REQUEST_TIMESTAMPS[0] > RATE_LIMIT_WINDOW:
        REQUEST_TIMESTAMPS.popleft()

    if len(REQUEST_TIMESTAMPS) >= SAFE_REQUESTS_PER_WINDOW:
        # Calculate time until we fall below the threshold
        sleep_for = RATE_LIMIT_WINDOW - (now - REQUEST_TIMESTAMPS[0])
        if sleep_for > 0:
            time.sleep(sleep_for)


def request_get(url: str, *, headers: Optional[dict] = None, params: Optional[dict] = None, max_retries: int = MAX_RETRIES):
    """
    Make a GET request with rate limiting, retry logic, and exponential backoff.
    
    Handles:
    - 429 (Too Many Requests) with Retry-After
    - 5xx errors with exponential backoff
    """
    session = get_session()
    attempt = 0
    backoff = 1.5
    
    while True:
        _respect_token_bucket()
        resp = session.get(url, headers=headers, params=params, timeout=HTTP_TIMEOUT)
        REQUEST_TIMESTAMPS.append(time.time())

        # Happy path
        if resp.status_code < 400:
            return resp

        # Handle 429 with Retry-After
        if resp.status_code == 429:
            retry_after = 0
            if 'Retry-After' in resp.headers:
                try:
                    retry_after = int(float(resp.headers['Retry-After']))
                except Exception:
                    retry_after = 0
            
            if retry_after == 0:
                # Try parsing JSON body for retry time
                try:
                    data = resp.json()
                    reason = data.get('reason', '')
                    m = re.search(r"(\d+)\s*second", reason)
                    if m:
                        retry_after = int(m.group(1))
                except Exception:
                    retry_after = 0
            
            time.sleep(max(1, retry_after or 12))
            continue

        # Handle 5xx with exponential backoff
        if 500 <= resp.status_code < 600 and attempt < max_retries:
            time.sleep(backoff)
            backoff *= BACKOFF_MULTIPLIER
            attempt += 1
            continue

        # Unhandled error
        return resp