import os
import pytest
from unittest.mock import patch, MagicMock
from openreview_mcp.tools.submissions import get_submission, get_pdf


@pytest.fixture
def mock_client():
    return MagicMock()


def _make_submission(note_id="note1", number=42):
    note = MagicMock()
    note.id = note_id
    note.number = number
    note.forum = note_id
    note.content = {
        "title": {"value": "A Great Paper"},
        "abstract": {"value": "We propose a novel method..."},
        "authors": {"value": ["Alice", "Bob"]},
        "authorids": {"value": ["~Alice1", "~Bob1"]},
        "keywords": {"value": ["deep learning", "nlp"]},
        "pdf": {"value": "/pdf/note1.pdf"},
        "venueid": {"value": "ICLR.cc/2025/Conference"},
    }
    note.readers = ["everyone"]
    note.cdate = 1700000000000
    return note


@pytest.mark.asyncio
async def test_get_submission_by_id(mock_client):
    mock_client.get_note.return_value = _make_submission()
    with patch("openreview_mcp.tools.submissions.get_client", return_value=mock_client):
        result = await get_submission(venue_id="ICLR.cc/2025/Conference", submission_id="note1")
    assert "A Great Paper" in result
    assert "Alice" in result
    assert "deep learning" in result
    mock_client.get_note.assert_called_once_with("note1")


@pytest.mark.asyncio
async def test_get_submission_by_number(mock_client):
    sub = _make_submission()
    mock_client.get_all_notes.return_value = [sub]
    with patch("openreview_mcp.tools.submissions.get_client", return_value=mock_client):
        result = await get_submission(venue_id="ICLR.cc/2025/Conference", submission_number=42)
    assert "A Great Paper" in result


@pytest.mark.asyncio
async def test_get_pdf_downloads_file(mock_client, tmp_path):
    mock_client.get_pdf.return_value = b"%PDF-1.4 fake content"
    with patch("openreview_mcp.tools.submissions.get_client", return_value=mock_client):
        with patch("openreview_mcp.tools.submissions.PDF_DIR", str(tmp_path)):
            result = await get_pdf(venue_id="ICLR.cc/2025/Conference", submission_id="note1")
    assert str(tmp_path) in result or "note1" in result
    files = list(tmp_path.iterdir())
    assert len(files) == 1
    assert files[0].read_bytes() == b"%PDF-1.4 fake content"
