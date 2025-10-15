from __future__ import annotations

from typing import Dict, Type


class ContractRegistry:
    """Simple in-memory registry for contract classes.

    Responsibilities:
    - Keep a mapping from API_NAME to class.
    - Provide retrieval helpers (get/list).
    """

    _registry: Dict[str, Type] = {}

    @classmethod
    def register(cls, api_name: str, klass: Type) -> None:
        """Register a class with its API_NAME."""
        if api_name in cls._registry:
            raise ValueError(f"Duplicate API_NAME registered: {api_name}")
        cls._registry[api_name] = klass

    @classmethod
    def get(cls, api_name: str) -> Type:
        """Retrieve a registered class by its API_NAME."""
        try:
            return cls._registry[api_name]
        except KeyError as e:
            raise KeyError(f"No class registered for API_NAME='{api_name}'") from e

    @classmethod
    def list(cls) -> dict[str, Type]:
        """Return a copy of the registry mapping."""
        return dict(cls._registry)
