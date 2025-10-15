from __future__ import annotations

from typing import Any


class ContractMeta(type):
    """Metaclass that enforces a simple API contract and auto-registers classes.

    Contract rules:
      - Class must define a string `API_NAME`.
      - Class must implement a callable `execute(self, **kwargs)` method.

    Side effects:
      - Upon definition, the class is added to `ContractRegistry` (by API_NAME).
      - Helpful error messages are raised at class creation time if the contract
        is violated.
    """

    def __new__(mcls, name: str, bases: tuple[type, ...], namespace: dict[str, Any]):
        cls = super().__new__(mcls, name, bases, namespace)

        # Skip checks on the abstract base itself
        if name == "BaseContract":
            return cls

        api_name = getattr(cls, "API_NAME", None)
        if not isinstance(api_name, str) or not api_name:
            raise TypeError(
                f"Class {name} must define a non-empty string API_NAME (metaclass ContractMeta)."
            )

        execute = getattr(cls, "execute", None)
        if not callable(execute):
            raise TypeError(
                f"Class {name} must implement a callable execute(self, **kwargs) method."
            )

        # Auto-register
        from app.metaprogramming.registry import ContractRegistry

        ContractRegistry.register(api_name, cls)
        return cls