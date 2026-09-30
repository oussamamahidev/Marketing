"""Mark a generated strategy as requiring a persisted human-approval boundary."""

from __future__ import annotations


def approval_boundary(state: dict[str, object]) -> dict[str, object]:
    """The graph cannot execute or publish; persistence resumes only after an approval decision."""
    if "proposal" not in state:
        return state
    return {"approval_required": True}
