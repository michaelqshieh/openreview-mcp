"""Confirmation tool for pending submissions."""
import openreview
from openreview_mcp.auth import get_client
from openreview_mcp.pending import pending_store
from openreview_mcp.server import mcp


def _execute_note_edit(client, payload: dict) -> dict:
    """Execute a post_note_edit call from a pending payload."""
    note_kwargs = {"content": payload["content"]}
    if "note_id" in payload:
        note_kwargs["id"] = payload["note_id"]
    if "note_forum" in payload:
        if payload["note_forum"]:
            note_kwargs["forum"] = payload["note_forum"]
        else:
            venue_id = payload.get("venue_id")
            sub_number = payload.get("submission_number")
            if venue_id and sub_number:
                notes = client.get_all_notes(
                    invitation=f"{venue_id}/-/Submission",
                    number=sub_number,
                )
                if notes:
                    note_kwargs["forum"] = notes[0].id
                    note_kwargs["replyto"] = notes[0].id
    if "note_replyto" in payload and payload["note_replyto"]:
        note_kwargs["replyto"] = payload["note_replyto"]
    if "readers" in payload:
        note_kwargs["readers"] = payload["readers"]

    edit = client.post_note_edit(
        invitation=payload["invitation"],
        signatures=payload["signatures"],
        note=openreview.api.Note(**note_kwargs),
    )
    return edit


@mcp.tool()
async def confirm_submission(confirmation_id: str) -> str:
    """Confirm and submit a pending review, meta-review, or comment to OpenReview.

    Args:
        confirmation_id: The confirmation ID returned by submit_review, submit_meta_review, post_comment, or message_reviewer.
    """
    item = pending_store.pop(confirmation_id)
    if not item:
        return f"Confirmation ID `{confirmation_id}` not found or already used. Please prepare the submission again."

    client = get_client()
    action = item["action"]
    payload = item["payload"]

    try:
        edit = _execute_note_edit(client, payload)
        # post_note_edit may return a dict or an Edit object
        if isinstance(edit, dict):
            note_id = edit.get("note", {}).get("id", "unknown")
        else:
            note_obj = getattr(edit, "note", None)
            note_id = getattr(note_obj, "id", "unknown") if note_obj else "unknown"
        action_labels = {
            "submit_review": "Review",
            "edit_review": "Review edit",
            "submit_meta_review": "Meta-review",
            "post_comment": "Comment",
            "message_reviewer": "Message",
        }
        label = action_labels.get(action, "Submission")
        return f"{label} posted successfully to OpenReview.\n\n**Note ID:** {note_id}\n**Action:** {action}"
    except Exception as e:
        pending_store.add(action=item["action"], payload=item["payload"], preview=item["preview"])
        return f"Failed to submit: {e}\n\nThe submission has been preserved — you can try again."
