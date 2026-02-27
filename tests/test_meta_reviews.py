import re
import pytest
from unittest.mock import patch, MagicMock
from openreview_mcp.tools.meta_reviews import submit_meta_review
from openreview_mcp.pending import PendingStore


@pytest.fixture
def mock_client():
    client = MagicMock()
    client.profile = MagicMock()
    client.profile.id = "~AC_User1"
    return client


@pytest.fixture
def fresh_store():
    store = PendingStore()
    with patch("openreview_mcp.tools.meta_reviews.pending_store", store):
        yield store


@pytest.mark.asyncio
async def test_submit_meta_review_creates_pending(mock_client, fresh_store):
    ac_group = MagicMock()
    ac_group.id = "Venue/Submission1/Area_Chair_XYZ"
    mock_client.get_groups.return_value = [ac_group]

    with patch("openreview_mcp.tools.meta_reviews.get_client", return_value=mock_client):
        result = await submit_meta_review(
            venue_id="Venue",
            submission_number=1,
            recommendation="Accept",
            metareview_text="Strong paper with clear contributions.",
            confidence=4,
        )

    assert "Confirmation ID" in result
    assert "Accept" in result
    assert "Strong paper" in result
    match = re.search(r"`(\w+)`", result)
    assert match
    cid = match.group(1)
    item = fresh_store.get(cid)
    assert item is not None
    assert item["action"] == "submit_meta_review"
