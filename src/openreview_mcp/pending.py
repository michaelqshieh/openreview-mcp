"""In-memory store for pending submissions awaiting user confirmation."""
import uuid


class PendingStore:
    def __init__(self):
        self._store: dict[str, dict] = {}

    def add(self, action: str, payload: dict, preview: str) -> str:
        """Store a pending action and return its confirmation ID."""
        confirmation_id = uuid.uuid4().hex[:12]
        self._store[confirmation_id] = {
            "action": action,
            "payload": payload,
            "preview": preview,
        }
        return confirmation_id

    def get(self, confirmation_id: str) -> dict | None:
        """Retrieve a pending action without removing it."""
        return self._store.get(confirmation_id)

    def pop(self, confirmation_id: str) -> dict | None:
        """Retrieve and remove a pending action."""
        return self._store.pop(confirmation_id, None)


# Singleton instance used by all tools
pending_store = PendingStore()
