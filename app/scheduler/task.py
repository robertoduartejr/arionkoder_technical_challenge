from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Optional, Set


@dataclass(order=True)
class Task:
    """Unit of work for the scheduler with priority and dependencies.

    Fields:
    - priority: smaller is higher priority (heap-friendly)
    - fn: the callable to run (pure or side-effecting)
    - args/kwargs: task parameters
    - depends_on: other task IDs that must complete successfully first
    - timeout: max seconds to wait for completion (best-effort)
    - id: unique identifier (string) for dependency tracking
    """

    priority: int
    id: str
    fn: Callable
    args: tuple = field(default_factory=tuple, compare=False)
    kwargs: dict = field(default_factory=dict, compare=False)
    depends_on: Set[str] = field(default_factory=set, compare=False)
    timeout: Optional[float] = field(default=None, compare=False)

    def __post_init__(self) -> None:
        if not callable(self.fn):
            raise TypeError("Task.fn must be callable")
