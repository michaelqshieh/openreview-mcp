"""Submission retrieval tools."""
import os
import tempfile
from datetime import datetime, timezone

from openreview_mcp.auth import get_client
from openreview_mcp.server import mcp

PDF_DIR = os.path.join(tempfile.gettempdir(), "openreview-mcp-pdfs")


@mcp.tool()
async def get_submission(
    venue_id: str,
    submission_id: str | None = None,
    submission_number: int | None = None,
) -> str:
    """Get full details of a submission (title, abstract, authors, keywords, etc.).

    Args:
        venue_id: The venue identifier (e.g., 'ICLR.cc/2025/Conference').
        submission_id: The submission's note ID. Provide this OR submission_number.
        submission_number: The submission's paper number. Provide this OR submission_id.
    """
    client = get_client()

    if submission_id:
        note = client.get_note(submission_id)
    elif submission_number is not None:
        notes = client.get_all_notes(
            invitation=f"{venue_id}/-/Submission",
            number=submission_number,
        )
        if not notes:
            return f"No submission found with number {submission_number} in {venue_id}."
        note = notes[0]
    else:
        return "Please provide either submission_id or submission_number."

    content = note.content
    title = content.get("title", {}).get("value", "Untitled")
    abstract = content.get("abstract", {}).get("value", "N/A")
    authors = content.get("authors", {}).get("value", [])
    keywords = content.get("keywords", {}).get("value", [])

    date_str = ""
    if note.cdate:
        dt = datetime.fromtimestamp(note.cdate / 1000, tz=timezone.utc)
        date_str = dt.strftime("%Y-%m-%d")

    lines = [
        f"# #{note.number}: {title}",
        f"",
        f"**ID:** {note.id}",
        f"**Forum:** https://openreview.net/forum?id={note.forum}",
    ]
    if date_str:
        lines.append(f"**Submitted:** {date_str}")
    if authors:
        lines.append(f"**Authors:** {', '.join(authors)}")
    if keywords:
        lines.append(f"**Keywords:** {', '.join(keywords)}")

    lines.append(f"\n## Abstract\n\n{abstract}")

    skip_keys = {"title", "abstract", "authors", "authorids", "keywords", "pdf", "venueid",
                 "venue", "TLDR", "_bibtex"}
    for key, val in content.items():
        if key not in skip_keys and isinstance(val, dict) and "value" in val:
            lines.append(f"\n**{key}:** {val['value']}")

    return "\n".join(lines)


@mcp.tool()
async def get_pdf(
    venue_id: str,
    submission_id: str | None = None,
    submission_number: int | None = None,
) -> str:
    """Download a submission's PDF and return the file path so you can read it.

    Args:
        venue_id: The venue identifier (e.g., 'ICLR.cc/2025/Conference').
        submission_id: The submission's note ID. Provide this OR submission_number.
        submission_number: The submission's paper number. Provide this OR submission_id.
    """
    client = get_client()

    note_id = submission_id
    if not note_id:
        if submission_number is not None:
            notes = client.get_all_notes(
                invitation=f"{venue_id}/-/Submission",
                number=submission_number,
            )
            if not notes:
                return f"No submission found with number {submission_number} in {venue_id}."
            note_id = notes[0].id
        else:
            return "Please provide either submission_id or submission_number."

    pdf_bytes = client.get_pdf(id=note_id)

    os.makedirs(PDF_DIR, exist_ok=True)
    safe_id = note_id.replace("/", "_").replace("..", "_")
    filename = f"{safe_id}.pdf"
    filepath = os.path.join(PDF_DIR, filename)

    with open(filepath, "wb") as f:
        f.write(pdf_bytes)

    return f"PDF downloaded to: {filepath}\n\nYou can now read this file to analyze the paper."
