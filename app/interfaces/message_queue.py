from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Mapping


class MessageQueue(ABC):
    """Abstract message queue producer.

    Responsibilities:
    - Provide a minimal publish interface to send a message.

    Methods:
    - publish(message): Send/emit one message to the queue.
    """


    @abstractmethod
    def publish(self, message: Mapping[str, Any]) -> None:
        """Publish a single message to the queue."""
        raise NotImplementedError