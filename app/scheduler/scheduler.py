from __future__ import annotations

import heapq
import time
from concurrent.futures import Future, TimeoutError
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from app.scheduler.task import Task
from app.scheduler.worker import WorkerPool
from app.utils.logger import get_logger


@dataclass
class TaskStatus:
    """Represents the runtime state of a task."""

    state: str  # PENDING/RUNNING/DONE/FAILED/TIMEOUT/CANCELLED/SKIPPED
    started_at: float | None = None
    finished_at: float | None = None
    error: str | None = None


class Scheduler:
    """Priority/dependency-aware scheduler with basic monitoring.

    Design choices (kept simple and readable):
    - Maintains a min-heap of tasks by priority.
    - Holds tasks until dependencies are DONE.
    - Submits eligible tasks to a WorkerPool.
    - Tracks status in-memory with timestamps.
    - Supports cancellation and timeouts (best-effort for processes).

    Public API:
    - add(task): enqueue a task
    - run_step(): submit as many ready tasks as possible, then poll statuses
    - cancel(task_id): mark a task as CANCELLED if not running
    - scale(workers): change worker pool size dynamically
    - status(): snapshot of states
    """

    def __init__(self, workers: int = 2):
        self._log = get_logger(self.__class__.__name__)
        self._pool = WorkerPool(workers)
        self._queue: List[Task] = []
        self._futures: Dict[str, Tuple[Future, Optional[float]]] = {}
        self._status: Dict[str, TaskStatus] = {}
        self._deps: Dict[str, set[str]] = {}  # dependency graph (task -> deps)

    # Submission
    def add(self, task: Task) -> None:
        """Add a new task to the scheduler queue."""
        if task.id in self._status:
            raise ValueError(f"Task with id '{task.id}' already exists")
        self._status[task.id] = TaskStatus(state="PENDING")
        self._deps[task.id] = set(task.depends_on)
        heapq.heappush(self._queue, task)

    def _ready(self, task: Task) -> bool:
        """Return True if all dependencies of this task are DONE."""
        deps = self._deps.get(task.id, set())
        return all(
            self._status.get(d, TaskStatus("PENDING")).state == "DONE"
            for d in deps
        )

    # Execution
    def run_step(self) -> None:
        """Run one scheduling step: submit ready tasks, then poll results.

        Call this in a loop/tick in real systems.
        Keeping it explicit makes behavior easy to reason about and test.
        """
        # Submit ready tasks
        pending: List[Task] = []
        while self._queue:
            task = heapq.heappop(self._queue)
            st = self._status[task.id]

            if st.state != "PENDING":
                continue  # may have been cancelled

            if not self._ready(task):
                pending.append(task)
                continue

            st.state = "RUNNING"
            st.started_at = time.time()

            fut = self._pool.submit(task.fn, *task.args, **task.kwargs)
            self._futures[task.id] = (fut, time.time() + task.timeout if task.timeout else None)

        # Push back tasks whose dependencies are not ready yet
        for task in pending:
            heapq.heappush(self._queue, task)

        # Poll futures to update status
        finished: List[str] = []
        for task_id, (fut, deadline) in list(self._futures.items()):
            st = self._status[task_id]
            try:
                if deadline is not None:
                    remaining = max(0.0, deadline - time.time())
                    fut.result(timeout=remaining)
                else:
                    fut.result(timeout=0.01)
            except TimeoutError:
                # Not done yet
                continue
            except Exception as exc:  # Task raised
                st.state = "FAILED"
                st.error = str(exc)
                st.finished_at = time.time()
                finished.append(task_id)
            else:
                st.state = "DONE"
                st.finished_at = time.time()
                finished.append(task_id)

        # Handle timeouts best-effort (cannot kill a running process easily here)
        now = time.time()
        for task_id, (fut, deadline) in list(self._futures.items()):
            if deadline is not None and now > deadline and not fut.done():
                st = self._status[task_id]
                st.state = "TIMEOUT"
                st.finished_at = now
                finished.append(task_id)

        for task_id in finished:
            self._futures.pop(task_id, None)

    # Control
    def cancel(self, task_id: str) -> bool:
        """Cancel a pending task if it hasn't started yet."""
        st = self._status.get(task_id)
        if not st:
            return False
        if st.state == "PENDING":
            st.state = "CANCELLED"
            # Remove from heap: rebuild without it (heap doesn't support delete)
            self._queue = [t for t in self._queue if t.id != task_id]
            heapq.heapify(self._queue)
            return True
        return False

    def scale(self, workers: int) -> None:
        """Change the number of worker processes."""
        self._pool.scale(workers)

    # Monitoring
    def status(self) -> Dict[str, TaskStatus]:
        """Return a snapshot of all task statuses."""
        return dict(self._status)

    def shutdown(self) -> None:
        """Shut down the underlying worker pool."""
        self._pool.shutdown()

if __name__ == "__main__":
    def work(x: int) -> int:
        return x * x

    scheduler = Scheduler()
    scheduler.add(Task(1, "task1", work, (2,)))
    scheduler.add(Task(2, "task2", work, (3,)))
    print(scheduler.status())
    scheduler.run_step()
    scheduler.run_step()
    print(scheduler.status())