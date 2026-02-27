import pytest
from unittest.mock import patch, MagicMock
from openreview_mcp.tools.discussion import get_discussion, post_comment, message_reviewer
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
    with patch("openreview_mcp.tools.discussion.pending_store", store):
        yield store


def _make_comment(sig, text, reply_to="note1"):
    note = MagicMock()
    note.id = f"comment_{sig}"
    note.signatures = [sig]
    note.content = {"comment": {"value": text}, "title": {"value": "Comment"}}
    note.replyto = reply_to
    note.cdate = 1700000000000
    note.readers = ["everyone"]
    note.invitations = ["Venue/Submission1/-/Official_Comment"]
    return note


def _make_submission(note_id="note1", number=1):
    note = MagicMock()
    note.id = note_id
    note.number = number
    note.forum = note_id
    note.content = {"title": {"value": "Paper Title"}}
    note.invitations = ["Venue/-/Submission"]
    return note


@pytest.mark.asyncio
async def test_get_discussion(mock_client):
    submission = _make_submission()
    mock_client.get_all_notes.side_effect = [
        [submission],
        [
            _make_comment("Venue/Submission1/Reviewer_ABCD", "I disagree with the approach"),
            _make_comment("Venue/Submission1/Area_Chair_XYZ", "Please clarify"),
        ],
    ]
    with patch("openreview_mcp.tools.discussion.get_client", return_value=mock_client):
        result = await get_discussion(venue_id="Venue", submission_number=1)
    assert "I disagree" in result
    assert "Please clarify" in result


@pytest.mark.asyncio
async def test_post_comment_creates_pending(mock_client, fresh_store):
    ac_group = MagicMock()
    ac_group.id = "Venue/Submission1/Area_Chair_XYZ"
    mock_client.get_groups.return_value = [ac_group]
    submission = _make_submission()
    mock_client.get_all_notes.return_value = [submission]
    with patch("openreview_mcp.tools.discussion.get_client", return_value=mock_client):
        result = await post_comment(
            venue_id="Venue",
            submission_number=1,
            comment_text="Please respond to reviewer concerns.",
        )
    assert "Confirmation ID" in result
    assert "Please respond" in result


@pytest.mark.asyncio
async def test_message_reviewer_includes_sac_and_pc(mock_client, fresh_store):
    ac_group = MagicMock()
    ac_group.id = "Venue/Submission1/Area_Chair_XYZ"
    mock_client.get_groups.return_value = [ac_group]
    submission = _make_submission()
    mock_client.get_all_notes.return_value = [submission]
    with patch("openreview_mcp.tools.discussion.get_client", return_value=mock_client):
        result = await message_reviewer(
            venue_id="Venue",
            submission_number=1,
            reviewer_id="Reviewer_ABCD",
            subject="Review reminder",
            message_text="Please submit your review by Friday.",
        )
    assert "Confirmation ID" in result
    assert "Senior_Area_Chairs" in result
    assert "Program_Chairs" in result
    assert "Review reminder" in result
