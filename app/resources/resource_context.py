from __future__ import annotations

import time
from contextlib import ExitStack
from dataclasses import dataclass
from typing import Iterable

from app.interfaces.resource import Resource
from app.utils.logger import get_logger


@dataclass
class _Perf:
    """Helper class to store start and end times of resource operations."""
    start_ns: int
    end_ns: int | None = None

    @property
    def duration_ms(self) -> float:
        """Return duration in milliseconds."""
        end = self.end_ns if self.end_ns is not None else time.perf_counter_ns()
        return (end - self.start_ns) / 1_000_000.0


class ResourceContext:
    """Manage multiple external resources with safety and metrics.

    Responsibilities:
    - Open a set of `Resource` objects and close them reliably.
    - Work correctly with nested context managers (uses ExitStack).
    - Log opening/closing times and durations.

    Public API:
    - add(resource): register a resource to be managed.
    - __enter__/__exit__: open/close everything with proper cleanup on errors.

    Notes:
    - If one resource fails to open, already opened ones are closed.
    - Timings are measured per resource to aid troubleshooting.
    """

    def __init__(self, resources: Iterable[Resource] | None = None):
        self._resources = list(resources or [])
        self._stack = ExitStack()
        self._perf: dict[str, _Perf] = {}
        self._log = get_logger(self.__class__.__name__)

    def add(self, resource: Resource) -> None:
        """Register a new resource to be managed."""
        self._resources.append(resource)

    def __enter__(self) -> ResourceContext:
        """Open all registered resources safely."""
        for r in self._resources:
            name = r.__class__.__name__
            self._log.info("opening %s", name)
            self._perf[name] = _Perf(start_ns=time.perf_counter_ns())

            # Use ExitStack to ensure LIFO cleanup even if open() raises later.
            self._stack.callback(self._close_with_metrics, r)

            r.open()
            self._log.info("opened %s", name)

        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        """Ensure proper cleanup even if exceptions occur."""
        self._stack.close()
        if exc:
            self._log.exception("exception while using resources: %s", exc)
            return False  # do not suppress exceptions
        return True

    def _close_with_metrics(self, r: Resource) -> None:
        """Close a resource and log duration metrics."""
        name = r.__class__.__name__
        try:
            r.close()
        finally:
            perf = self._perf.get(name)
            if perf:
                perf.end_ns = time.perf_counter_ns()
                self._log.info("closed %s | %.2f ms", name, perf.duration_ms)

    def timings(self) -> dict[str, float]:
        """Return milliseconds spent per resource (if already closed)."""
        return {k: v.duration_ms for k, v in self._perf.items()}


if __name__ == "__main__":
    class DummyResource(Resource):
        def open(self) -> None:
            print("opening")

        def close(self) -> None:
            print("closing")

    class DummyResource2(Resource):
        def open(self) -> None:
            print("opening2")

        def close(self) -> None:
            print("closing2")

    with ResourceContext([DummyResource(), DummyResource2()]):
        print("using resources")