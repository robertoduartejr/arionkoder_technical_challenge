from __future__ import annotations

from abc import ABC, abstractmethod


class Resource(ABC):
    """Abstract external resource.


    Responsibilities:
    - Represent something that needs acquisition/release (DB connection, API client, etc.).
    - Work well with a context manager that will manage it (see ResourceContext).


    Methods:
    - open(): Acquire underlying resource.
    - close(): Release underlying resource.
    """


    @abstractmethod
    def open(self) -> None:
        """Acquire the underlying resource (connect/login/etc.)."""
        raise NotImplementedError


    @abstractmethod
    def close(self) -> None:
        """Release the underlying resource (disconnect/logout/etc.)."""
        raise NotImplementedError