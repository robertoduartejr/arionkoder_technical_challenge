from __future__ import annotations

from concurrent.futures import Future, ProcessPoolExecutor
from typing import Callable


class WorkerPool:
    """Simple wrapper around ProcessPoolExecutor with dynamic scaling.

    Responsibilities:
    - Execute callables in separate processes.
    - Allow resizing by recreating the underlying pool (simple, explicit design).

    Public API:
    - submit(fn, *a, **kw) -> Future
    - scale(max_workers)
    - shutdown()
    """

    def __init__(self, max_workers: int = 2):
        self._max_workers = max_workers
        self._pool = ProcessPoolExecutor(max_workers=max_workers)

    def submit(self, fn: Callable, *a, **kw) -> Future:
        """Submit a callable to be executed asynchronously."""
        return self._pool.submit(fn, *a, **kw)

    def scale(self, max_workers: int) -> None:
        """Resize the pool by recreating it (simple but effective)."""
        if max_workers == self._max_workers:
            return
        # Recreate the pool to apply new size. Existing futures keep running.
        self._pool.shutdown(wait=False, cancel_futures=False)
        self._max_workers = max_workers
        self._pool = ProcessPoolExecutor(max_workers=max_workers)

    def shutdown(self) -> None:
        """Shut down the pool and cancel remaining tasks."""
        self._pool.shutdown(wait=True, cancel_futures=True)

if __name__ == "__main__":
    def work(x: int) -> int:
        return x * x

    pool = WorkerPool()

    for i in range(10):
        future = pool.submit(work, i)
        print(future.result())
    future = pool.submit(work, 2)
    print(future.result())