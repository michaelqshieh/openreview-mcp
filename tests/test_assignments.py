import pytest
from unittest.mock import patch, MagicMock
from openreview_mcp.tools.assignments import list_assignments


@pytest.fixture
def mock_client():
    client = MagicMock()
    client.profile = MagicMock()
    client.profile.id = "~Test_User1"
    return client


def _make_edge(head):
    edge = MagicMock()
    edge.head = head
    return edge


def _make_note(note_id, number, title, abstract="Abstract text"):
    note = MagicMock()
    note.id = note_id
    note.number = number
    note.content = {
        "title": {"value": title},
        "abstract": {"value": abstract},
    }
    note.cdate = 1700000000000
    return note


@pytest.mark.asyncio
async def test_list_assignments_as_reviewer(mock_client):
    mock_client.get_all_edges.return_value = [_make_edge("note1"), _make_edge("note2")]
    mock_client.get_note.side_effect = [
        _make_note("note1", 42, "Paper A"),
        _make_note("note2", 99, "Paper B"),
    ]

    with patch("openreview_mcp.tools.assignments.get_client", return_value=mock_client):
        result = await list_assignments(venue_id="ICLR.cc/2025/Conference", role="reviewer")

    assert "Paper A" in result
    assert "Paper B" in result
    assert "#42" in result
    assert "#99" in result
    mock_client.get_all_edges.assert_called_once_with(
        invitation="ICLR.cc/2025/Conference/Reviewers/-/Assignment",
        tail="~Test_User1",
    )


@pytest.mark.asyncio
async def test_list_assignments_as_area_chair(mock_client):
    mock_client.get_all_edges.return_value = [_make_edge("note1")]
    mock_client.get_note.return_value = _make_note("note1", 10, "Paper X")

    with patch("openreview_mcp.tools.assignments.get_client", return_value=mock_client):
        result = await list_assignments(venue_id="ICLR.cc/2025/Conference", role="area_chair")

    mock_client.get_all_edges.assert_called_once_with(
        invitation="ICLR.cc/2025/Conference/Area_Chairs/-/Assignment",
        tail="~Test_User1",
    )
    assert "Paper X" in result


@pytest.mark.asyncio
async def test_list_assignments_empty(mock_client):
    mock_client.get_all_edges.return_value = []
    with patch("openreview_mcp.tools.assignments.get_client", return_value=mock_client):
        result = await list_assignments(venue_id="ICLR.cc/2025/Conference", role="reviewer")
    assert "no paper" in result.lower() or "No papers" in result
