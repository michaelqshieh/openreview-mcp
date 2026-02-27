"""Review tools — reading, submitting, and editing reviews."""
from datetime import datetime, timezone

import openreview
from openreview_mcp.auth import get_client
from openreview_mcp.pending import pending_store
from openreview_mcp.server import mcp

ROLE_MAP = {
    "reviewer": "Reviewers",
    "area_chair": "Area_Chairs",
    "senior_area_chair": "Senior_Area_Chairs",
}


@mcp.tool()
async def get_reviews(
    venue_id: str,
    submission_id: str | None = None,
    submission_number: int | None = None,
) -> str:
    """Get all official reviews for a submission.

    Args:
        venue_id: The venue identifier (e.g., 'ICLR.cc/2025/Conference').
        submission_id: The submission's note ID. Provide this OR submission_number.
        submission_number: The paper number. Provide this OR submission_id.
    """
    client = get_client()
    paper_number = submission_number
    if submission_id and not paper_number:
        note = client.get_note(submission_id)
        paper_number = note.number
    if paper_number is None:
        return "Please provide either submission_id or submission_number."

    reviews = client.get_all_notes(
        invitation=f"{venue_id}/Submission{paper_number}/-/Official_Review"
    )
    if not reviews:
        return f"No reviews found for Submission #{paper_number}."

    lines = [f"## Reviews for Submission #{paper_number} ({len(reviews)} total)\n"]
    for review in reviews:
        sig = review.signatures[0] if review.signatures else "Unknown"
        reviewer_short = sig.split("/")[-1] if "/" in sig else sig
        content = review.content
        rating = content.get("rating", {}).get("value", "N/A")
        confidence = content.get("confidence", {}).get("value", "N/A")
        title = content.get("title", {}).get("value", "")
        text = content.get("review", {}).get("value", "No review text")
        date_str = ""
        if review.cdate:
            dt = datetime.fromtimestamp(review.cdate / 1000, tz=timezone.utc)
            date_str = f" ({dt.strftime('%Y-%m-%d')})"
        lines.append(f"### {reviewer_short}{date_str}")
        lines.append(f"**Rating:** {rating} | **Confidence:** {confidence}")
        if title:
            lines.append(f"**Title:** {title}")
        lines.append(f"\n{text}\n")
        lines.append("---\n")
    return "\n".join(lines)


@mcp.tool()
async def get_review_status(venue_id: str, role: str = "area_chair") -> str:
    """Check review completion status for all your assigned papers.

    Args:
        venue_id: The venue identifier.
        role: Your role — 'reviewer', 'area_chair', or 'senior_area_chair'. Default: 'area_chair'.
    """
    client = get_client()
    profile_id = client.profile.id
    group_name = ROLE_MAP.get(role)
    if not group_name:
        return f"Unknown role '{role}'."

    my_edges = client.get_all_edges(
        invitation=f"{venue_id}/{group_name}/-/Assignment",
        tail=profile_id,
    )
    if not my_edges:
        return f"No papers assigned to you as {role} for {venue_id}."

    lines = [f"## Review Status for {venue_id} (as {role})\n"]
    total_complete = 0
    total_papers = len(my_edges)

    for edge in my_edges:
        note = client.get_note(edge.head)
        title = note.content.get("title", {}).get("value", "Untitled")
        paper_number = note.number
        reviewer_edges = client.get_all_edges(
            invitation=f"{venue_id}/Reviewers/-/Assignment",
            head=edge.head,
        )
        expected = len(reviewer_edges)
        reviews = client.get_all_notes(
            invitation=f"{venue_id}/Submission{paper_number}/-/Official_Review"
        )
        submitted = len(reviews)
        status = "COMPLETE" if submitted >= expected else "INCOMPLETE"
        if submitted >= expected:
            total_complete += 1
        lines.append(f"- **#{paper_number}: {title}** — {submitted}/{expected} reviews [{status}]")

    lines.insert(1, f"**Overall:** {total_complete}/{total_papers} papers have all reviews in.\n")
    return "\n".join(lines)


@mcp.tool()
async def submit_review(
    venue_id: str,
    submission_number: int,
    rating: int,
    confidence: int,
    review_text: str,
    title: str = "Official Review",
    strengths: str | None = None,
    weaknesses: str | None = None,
    questions: str | None = None,
    limitations: str | None = None,
    ethics_flag: bool = False,
) -> str:
    """Prepare a review for submission. Returns a preview — call confirm_submission to actually post it.

    Args:
        venue_id: The venue identifier.
        submission_number: The paper number.
        rating: Numerical rating (scale depends on venue).
        confidence: Your confidence level (scale depends on venue).
        review_text: The main review text.
        title: Review title. Default: 'Official Review'.
        strengths: Paper strengths (if venue uses separate fields).
        weaknesses: Paper weaknesses (if venue uses separate fields).
        questions: Questions for the authors.
        limitations: Limitations discussion.
        ethics_flag: Whether to flag ethics concerns.
    """
    content = {
        "title": {"value": title},
        "review": {"value": review_text},
        "rating": {"value": rating},
        "confidence": {"value": confidence},
    }
    if strengths:
        content["strengths"] = {"value": strengths}
    if weaknesses:
        content["weaknesses"] = {"value": weaknesses}
    if questions:
        content["questions"] = {"value": questions}
    if limitations:
        content["limitations"] = {"value": limitations}
    if ethics_flag:
        content["ethics_flag"] = {"value": "Yes"}

    client = get_client()
    profile_id = client.profile.id
    anon_groups = client.get_groups(
        prefix=f"{venue_id}/Submission{submission_number}/Reviewer_",
        signatory=profile_id,
    )
    if not anon_groups:
        return f"Could not find your anonymous reviewer group for Submission #{submission_number}. Are you assigned as a reviewer?"

    anon_id = anon_groups[0].id
    payload = {
        "invitation": f"{venue_id}/Submission{submission_number}/-/Official_Review",
        "signatures": [anon_id],
        "content": content,
    }

    preview_lines = [
        f"## Review Preview for Submission #{submission_number}",
        f"**Signing as:** {anon_id}",
        f"**Rating:** {rating}",
        f"**Confidence:** {confidence}",
        f"\n### {title}\n",
        review_text,
    ]
    if strengths:
        preview_lines.append(f"\n**Strengths:** {strengths}")
    if weaknesses:
        preview_lines.append(f"\n**Weaknesses:** {weaknesses}")
    if questions:
        preview_lines.append(f"\n**Questions:** {questions}")

    preview = "\n".join(preview_lines)
    confirmation_id = pending_store.add(action="submit_review", payload=payload, preview=preview)
    return f"{preview}\n\n---\n**Confirmation ID:** `{confirmation_id}`\n\nCall `confirm_submission` with this ID to post the review to OpenReview."


@mcp.tool()
async def edit_review(
    venue_id: str,
    submission_number: int,
    review_text: str | None = None,
    rating: int | None = None,
    confidence: int | None = None,
    title: str | None = None,
    strengths: str | None = None,
    weaknesses: str | None = None,
    questions: str | None = None,
) -> str:
    """Edit your existing review. Returns a preview — call confirm_submission to actually post the edit.

    Args:
        venue_id: The venue identifier.
        submission_number: The paper number.
        review_text: Updated review text.
        rating: Updated rating.
        confidence: Updated confidence.
        title: Updated title.
        strengths: Updated strengths.
        weaknesses: Updated weaknesses.
        questions: Updated questions.
    """
    client = get_client()
    profile_id = client.profile.id
    anon_groups = client.get_groups(
        prefix=f"{venue_id}/Submission{submission_number}/Reviewer_",
        signatory=profile_id,
    )
    if not anon_groups:
        return f"Could not find your anonymous reviewer group for Submission #{submission_number}."

    anon_id = anon_groups[0].id
    existing_reviews = client.get_all_notes(
        invitation=f"{venue_id}/Submission{submission_number}/-/Official_Review",
        signature=anon_id,
    )
    if not existing_reviews:
        return f"No existing review found for Submission #{submission_number} by you."

    existing = existing_reviews[0]
    content = dict(existing.content)
    if title is not None:
        content["title"] = {"value": title}
    if review_text is not None:
        content["review"] = {"value": review_text}
    if rating is not None:
        content["rating"] = {"value": rating}
    if confidence is not None:
        content["confidence"] = {"value": confidence}
    if strengths is not None:
        content["strengths"] = {"value": strengths}
    if weaknesses is not None:
        content["weaknesses"] = {"value": weaknesses}
    if questions is not None:
        content["questions"] = {"value": questions}

    payload = {
        "invitation": f"{venue_id}/Submission{submission_number}/-/Official_Review",
        "signatures": [anon_id],
        "note_id": existing.id,
        "content": content,
    }
    preview_lines = [
        f"## Edited Review Preview for Submission #{submission_number}",
        f"**Editing note:** {existing.id}",
        f"**Rating:** {content.get('rating', {}).get('value', 'N/A')}",
        f"**Confidence:** {content.get('confidence', {}).get('value', 'N/A')}",
    ]
    review_val = content.get("review", {}).get("value", "")
    if review_val:
        preview_lines.append(f"\n{review_val}")

    preview = "\n".join(preview_lines)
    confirmation_id = pending_store.add(action="edit_review", payload=payload, preview=preview)
    return f"{preview}\n\n---\n**Confirmation ID:** `{confirmation_id}`\n\nCall `confirm_submission` with this ID to update the review."
