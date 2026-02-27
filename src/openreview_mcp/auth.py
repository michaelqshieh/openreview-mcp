"""OpenReview client initialization."""
import os

import openreview
from dotenv import load_dotenv

load_dotenv()

_client = None


def get_client() -> openreview.api.OpenReviewClient:
    """Get or create the OpenReview API client."""
    global _client
    if _client is not None:
        return _client

    username = os.environ.get("OPENREVIEW_USERNAME")
    password = os.environ.get("OPENREVIEW_PASSWORD")
    baseurl = os.environ.get("OPENREVIEW_BASEURL", "https://api2.openreview.net")

    if not username:
        raise ValueError("OPENREVIEW_USERNAME environment variable is required")
    if not password:
        raise ValueError("OPENREVIEW_PASSWORD environment variable is required")

    _client = openreview.api.OpenReviewClient(
        baseurl=baseurl,
        username=username,
        password=password,
    )
    return _client


def reset_client():
    """Reset the cached client (for testing)."""
    global _client
    _client = None
