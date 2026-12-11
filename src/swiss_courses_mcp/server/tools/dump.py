"""Turn models into plain JSON-ready dicts for tool results."""

from typing import Any

from pydantic import BaseModel


def dump(model: BaseModel) -> dict[str, Any]:
    """camelCase, JSON-safe, without empty fields."""
    return model.model_dump(mode="json", by_alias=True, exclude_none=True)
