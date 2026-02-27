"""Discussion and comment tools."""
from datetime import datetime, timezone

from openreview_mcp.auth import get_client
from openreview_mcp.pending import pending_store
from openreview_mcp.server import mcp


def _resolve_submission(client, venue_id: str, submission_id=None, submission_number=None):
    """Resolve a submission note from ID or number."""
    if submission_id:
        return client.get_note(submission_id)
    if submission_number is not None:
        notes = client.get_all_notes(
            invitation=f"{venue_id}/-/Submission",
            number=submission_number,
        )
        return notes[0] if notes else None
    return None


@mcp.tool()
async def get_discussion(
    venue_id: str,
    submission_id: str | None = None,
    submission_number: int | None = None,
) -> str:
    """Get all discussion comments on a submission (rebuttals, reviewer responses, AC comments).

    Args:
        venue_id: The venue identifier.
        submission_id: The submission's note ID. Provide this OR submission_number.
        submission_number: The paper number. Provide this OR submission_id.
    """
    client = get_client()
    note = _resolve_submission(client, venue_id, submission_id, submission_number)
    if not note:
        return "Submission not found."

    all_notes = client.get_all_notes(forum=note.id)
    comments = []
    for n in all_notes:
        if n.id == note.id:
            continue
        invitations = n.invitations or []
        is_review = any(
            inv.endswith("Official_Review") or inv.endswith("Meta_Review") or inv.endswith("Decision")
            for inv in invitations
        )
        if not is_review:
            comments.append(n)

    if not comments:
        return f"No discussion comments found for Submission #{note.number}."

    comments.sort(key=lambda c: c.cdate or 0)
    lines = [f"## Discussion for Submission #{note.number} ({len(comments)} comment(s))\n"]

    for comment in comments:
        sig = comment.signatures[0] if comment.signatures else "Unknown"
        author_short = sig.split("/")[-1] if "/" in sig else sig
        text = comment.content.get("comment", {}).get("value", "")
        if not text:
            text = comment.content.get("rebuttal", {}).get("value", "")
        if not text:
            for key, val in comment.content.items():
                if isinstance(val, dict) and "value" in val and isinstance(val["value"], str):
                    text = val["value"]
                    break
        title = comment.content.get("title", {}).get("value", "")
        date_str = ""
        if comment.cdate:
            dt = datetime.fromtimestamp(comment.cdate / 1000, tz=timezone.utc)
            date_str = f" ({dt.strftime('%Y-%m-%d %H:%M UTC')})"
        readers_str = ", ".join(comment.readers) if comment.readers else "N/A"
        inv_names = [inv.split("/")[-1] for inv in (comment.invitations or [])]
        lines.append(f"### {author_short}{date_str}")
        if title:
            lines.append(f"**{title}**")
        lines.append(f"*Type: {', '.join(inv_names)}* | *Visible to: {readers_str}*")
        lines.append(f"\n{text}\n")
        lines.append("---\n")
    return "\n".join(lines)


@mcp.tool()
async def post_comment(
    venue_id: str,
    submission_number: int,
    comment_text: str,
    readers: list[str] | None = None,
) -> str:
    """Post a comment on a submission. Returns a preview — call confirm_submission to post it.

    Default readers include ACs, SACs, and PCs. Override with the readers parameter.

    Args:
        venue_id: The venue identifier.
        submission_number: The paper number.
        comment_text: The comment text.
        readers: Who can see this comment. Defaults to ACs + SACs + PCs + Reviewers for the paper.
    """
    client = get_client()
    profile_id = client.profile.id

    note = _resolve_submission(client, venue_id, submission_number=submission_number)
    if not note:
        return f"Submission #{submission_number} not found."

    signer_id = None
    for role_prefix in ["Area_Chair_", "Reviewer_", "Senior_Area_Chair_"]:
        groups = client.get_groups(
            prefix=f"{venue_id}/Submission{submission_number}/{role_prefix}",
            signatory=profile_id,
        )
        if groups:
            signer_id = groups[0].id
            break
    if not signer_id:
        return f"Could not find your anonymous group for Submission #{submission_number}."

    if readers is None:
        readers = [
            f"{venue_id}/Program_Chairs",
            f"{venue_id}/Submission{submission_number}/Senior_Area_Chairs",
            f"{venue_id}/Submission{submission_number}/Area_Chairs",
            f"{venue_id}/Submission{submission_number}/Reviewers",
        ]

    payload = {
        "invitation": f"{venue_id}/Submission{submission_number}/-/Official_Comment",
        "signatures": [signer_id],
        "note_forum": note.id,
        "note_replyto": note.id,
        "readers": readers,
        "content": {"comment": {"value": comment_text}},
    }
    readers_display = "\n".join(f"  - {r}" for r in readers)
    preview = "\n".join([
        f"## Comment Preview for Submission #{submission_number}",
        f"**Signing as:** {signer_id}",
        f"**Visible to:**\n{readers_display}",
        f"\n{comment_text}",
    ])
    confirmation_id = pending_store.add(action="post_comment", payload=payload, preview=preview)
    return f"{preview}\n\n---\n**Confirmation ID:** `{confirmation_id}`\n\nCall `confirm_submission` with this ID to post the comment."


@mcp.tool()
async def message_reviewer(
    venue_id: str,
    submission_number: int,
    reviewer_id: str,
    subject: str,
    message_text: str,
) -> str:
    """Send a private message to a specific reviewer. Visible to the reviewer, ACs, SACs, and PCs.

    Returns a preview — call confirm_submission to actually send it.

    Args:
        venue_id: The venue identifier.
        submission_number: The paper number.
        reviewer_id: The reviewer's anonymous ID (e.g., 'Reviewer_ABCD').
        subject: Message subject line.
        message_text: Message body.
    """
    client = get_client()
    profile_id = client.profile.id

    ac_groups = client.get_groups(
        prefix=f"{venue_id}/Submission{submission_number}/Area_Chair_",
        signatory=profile_id,
    )
    if not ac_groups:
        return f"Could not find your AC group for Submission #{submission_number}."

    ac_anon_id = ac_groups[0].id
    reviewer_group = f"{venue_id}/Submission{submission_number}/{reviewer_id}"

    readers = [
        f"{venue_id}/Program_Chairs",
        f"{venue_id}/Submission{submission_number}/Senior_Area_Chairs",
        f"{venue_id}/Submission{submission_number}/Area_Chairs",
        reviewer_group,
    ]

    # Resolve the submission to get forum/replyto eagerly
    note = _resolve_submission(client, venue_id, submission_number=submission_number)
    note_forum = note.id if note else None
    note_replyto = note.id if note else None

    payload = {
        "invitation": f"{venue_id}/Submission{submission_number}/-/Official_Comment",
        "signatures": [ac_anon_id],
        "note_forum": note_forum,
        "note_replyto": note_replyto,
        "readers": readers,
        "content": {
            "title": {"value": subject},
            "comment": {"value": message_text},
        },
    }
    readers_display = "\n".join(f"  - {r}" for r in readers)
    preview = "\n".join([
        f"## Message to {reviewer_id} (Submission #{submission_number})",
        f"**From:** {ac_anon_id}",
        f"**Subject:** {subject}",
        f"**Visible to:**\n{readers_display}",
        f"\n{message_text}",
    ])
    confirmation_id = pending_store.add(action="message_reviewer", payload=payload, preview=preview)
    return f"{preview}\n\n---\n**Confirmation ID:** `{confirmation_id}`\n\nCall `confirm_submission` with this ID to send the message."
