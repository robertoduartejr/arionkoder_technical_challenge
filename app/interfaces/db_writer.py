from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Mapping


class DBWriter(ABC):
    """Abstract DB writer.

    Responsibilities:
    - Provide a minimal interface to persist a record.
    - Keep the contract small.

    Methods:
    - write(record): Persist one normalized record.
    """

    @abstractmethod
    def write(self, record: Mapping[str, Any]) -> None:
        """Persist a single normalized record.
        Keep it small and atomic; the pipeline will call this in a streaming way.
        """
        raise NotImplementedError