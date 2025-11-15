import requests
from config.constants import USER_AGENT

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": USER_AGENT
})

def get_session():
    """Return the HTTP session."""
    return SESSION