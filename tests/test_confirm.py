import pytest
from unittest.mock import patch, MagicMock
from openreview_mcp.tools.confirm import confirm_submission
from openreview_mcp.pending import PendingStore


@pytest.fixture
def mock_client():
    client = MagicMock()
    client.post_note_edit.return_value = {"id": "edit123", "note": {"id": "note456"}}
    return client


@pytest.fixture
def store_with_review():
    store = PendingStore()
    cid = store.add(
        action="submit_review",
        payload={
            "invitation": "Venue/Submission1/-/Official_Review",
            "signatures": ["Venue/Submission1/Reviewer_ABCD"],
            "content": {"rating": {"value": 8}},
        },
        preview="Review preview",
    )
    return store, cid


@pytest.mark.asyncio
async def test_confirm_submission_posts_review(mock_client, store_with_review):
    store, cid = store_with_review
    with patch("openreview_mcp.tools.confirm.get_client", return_value=mock_client):
        with patch("openreview_mcp.tools.confirm.pending_store", store):
            result = await confirm_submission(confirmation_id=cid)
    assert "successfully" in result.lower() or "posted" in result.lower()
    mock_client.post_note_edit.assert_called_once()
    assert store.get(cid) is None


@pytest.mark.asyncio
async def test_confirm_invalid_id():
    store = PendingStore()
    with patch("openreview_mcp.tools.confirm.pending_store", store):
        result = await confirm_submission(confirmation_id="nonexistent")
    assert "not found" in result.lower() or "invalid" in result.lower()
