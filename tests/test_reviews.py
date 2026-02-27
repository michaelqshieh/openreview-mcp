import pytest
from unittest.mock import patch, MagicMock
from openreview_mcp.tools.reviews import get_reviews, get_review_status, submit_review, edit_review
from openreview_mcp.pending import PendingStore


@pytest.fixture
def mock_client():
    client = MagicMock()
    client.profile = MagicMock()
    client.profile.id = "~Test_User1"
    return client


def _make_review(reviewer_id, rating, confidence, text="Good paper"):
    review = MagicMock()
    review.id = f"review_{reviewer_id}"
    review.signatures = [f"Venue/Submission1/{reviewer_id}"]
    review.content = {
        "title": {"value": "Review"},
        "review": {"value": text},
        "rating": {"value": rating},
        "confidence": {"value": confidence},
    }
    review.cdate = 1700000000000
    review.invitations = ["Venue/Submission1/-/Official_Review"]
    return review


def _make_edge(head, tail="~Someone1"):
    edge = MagicMock()
    edge.head = head
    edge.tail = tail
    return edge


def _make_note(note_id, number, title):
    note = MagicMock()
    note.id = note_id
    note.number = number
    note.forum = note_id
    note.content = {"title": {"value": title}}
    return note


@pytest.mark.asyncio
async def test_get_reviews(mock_client):
    mock_client.get_all_notes.return_value = [
        _make_review("Reviewer_ABCD", 8, 4, "Excellent work"),
        _make_review("Reviewer_EFGH", 5, 3, "Needs improvement"),
    ]
    with patch("openreview_mcp.tools.reviews.get_client", return_value=mock_client):
        result = await get_reviews(venue_id="Venue", submission_number=1)
    assert "Excellent work" in result
    assert "Needs improvement" in result
    assert "8" in result
    assert "5" in result


@pytest.mark.asyncio
async def test_get_review_status(mock_client):
    mock_client.get_all_edges.side_effect = [
        [_make_edge("note1", "~Test_User1"), _make_edge("note2", "~Test_User1")],
        [_make_edge("note1", "~R1"), _make_edge("note1", "~R2"), _make_edge("note1", "~R3")],
        [_make_edge("note2", "~R4"), _make_edge("note2", "~R5")],
    ]
    mock_client.get_note.side_effect = [
        _make_note("note1", 1, "Paper A"),
        _make_note("note2", 2, "Paper B"),
    ]
    mock_client.get_all_notes.side_effect = [
        [_make_review("R1", 8, 4), _make_review("R2", 6, 3)],
        [],
    ]
    with patch("openreview_mcp.tools.reviews.get_client", return_value=mock_client):
        result = await get_review_status(venue_id="Venue", role="area_chair")
    assert "Paper A" in result
    assert "Paper B" in result
    assert "2/3" in result
    assert "0/2" in result


@pytest.fixture
def fresh_store():
    store = PendingStore()
    with patch("openreview_mcp.tools.reviews.pending_store", store):
        yield store


@pytest.mark.asyncio
async def test_submit_review_creates_pending(mock_client, fresh_store):
    anon_group = MagicMock()
    anon_group.id = "Venue/Submission1/Reviewer_ABCD"
    mock_client.get_groups.return_value = [anon_group]

    with patch("openreview_mcp.tools.reviews.get_client", return_value=mock_client):
        result = await submit_review(
            venue_id="Venue",
            submission_number=1,
            rating=8,
            confidence=4,
            review_text="This is an excellent paper.",
            strengths="Strong methodology",
            weaknesses="Limited experiments",
        )

    assert "Confirmation ID" in result
    assert "8" in result
    assert "excellent paper" in result
    assert "Strong methodology" in result

    # Verify pending store entry
    import re
    match = re.search(r"`(\w+)`", result)
    assert match
    cid = match.group(1)
    item = fresh_store.get(cid)
    assert item is not None
    assert item["action"] == "submit_review"
    assert item["payload"]["signatures"] == ["Venue/Submission1/Reviewer_ABCD"]
    assert item["payload"]["content"]["rating"]["value"] == 8


@pytest.mark.asyncio
async def test_edit_review_merges_fields(mock_client, fresh_store):
    anon_group = MagicMock()
    anon_group.id = "Venue/Submission1/Reviewer_ABCD"
    mock_client.get_groups.return_value = [anon_group]

    existing_review = MagicMock()
    existing_review.id = "review123"
    existing_review.content = {
        "title": {"value": "Original Title"},
        "review": {"value": "Original text"},
        "rating": {"value": 6},
        "confidence": {"value": 3},
    }
    mock_client.get_all_notes.return_value = [existing_review]

    with patch("openreview_mcp.tools.reviews.get_client", return_value=mock_client):
        result = await edit_review(
            venue_id="Venue",
            submission_number=1,
            rating=8,  # Only updating rating
        )

    assert "Confirmation ID" in result
    assert "8" in result  # Updated rating

    import re
    match = re.search(r"`(\w+)`", result)
    cid = match.group(1)
    item = fresh_store.get(cid)
    assert item["action"] == "edit_review"
    assert item["payload"]["note_id"] == "review123"
    assert item["payload"]["content"]["rating"]["value"] == 8
    assert item["payload"]["content"]["review"]["value"] == "Original text"  # Preserved
