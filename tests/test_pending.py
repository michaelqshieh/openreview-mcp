import pytest
from openreview_mcp.pending import PendingStore


def test_store_and_retrieve():
    store = PendingStore()
    cid = store.add(
        action="submit_review",
        payload={"rating": 8, "review": "Good paper"},
        preview="Rating: 8\nReview: Good paper",
    )
    item = store.get(cid)
    assert item is not None
    assert item["action"] == "submit_review"
    assert item["payload"]["rating"] == 8
    assert item["preview"] == "Rating: 8\nReview: Good paper"


def test_pop_removes_item():
    store = PendingStore()
    cid = store.add(action="submit_review", payload={}, preview="")
    item = store.pop(cid)
    assert item is not None
    assert store.get(cid) is None


def test_get_nonexistent_returns_none():
    store = PendingStore()
    assert store.get("nonexistent") is None


def test_pop_nonexistent_returns_none():
    store = PendingStore()
    assert store.pop("nonexistent") is None
