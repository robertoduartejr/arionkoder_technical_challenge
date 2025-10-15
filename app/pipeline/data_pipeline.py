from __future__ import annotations

from collections import Counter
from typing import Any, Callable, Iterable, Mapping

from app.interfaces.db_writer import DBWriter
from app.interfaces.message_queue import MessageQueue
from app.utils.logger import get_logger


class DataPipeline:
    """Memory-efficient streaming data pipeline.


    Responsibilities:
    - Consume a stream of JSON objects lazily (generators/iterators).
    - Transform/normalize each item with a provided pure function.
    - Aggregate simple metrics on the fly (constant memory via counters).
    - Write each transformed item to a DB and also publish to a message queue.


    Characteristics:
    - Backpressure-friendly: processes items one-by-one, no unbounded buffers.
    - Constant memory: uses O(1) state plus tiny counters.
    - Dependency Injection: accepts `DBWriter` and `MessageQueue` abstractions.


    Public API:
    - run(stream, transform_fn): iterate, transform, persist, publish; return summary.
    """


    def __init__(self, db_writer: DBWriter, mq: MessageQueue):
        self._db = db_writer
        self._mq = mq
        self._log = get_logger(self.__class__.__name__)


    def run(
    self,
    stream: Iterable[Mapping[str, Any]],
    transform_fn: Callable[[Mapping[str, Any]], Mapping[str, Any]],
    ) -> Mapping[str, Any]:
        """Process the stream lazily and return a small summary.

        Args:
        stream: Any iterable of JSON-like dicts. It can be a generator.
        transform_fn: A stateless function applied to each record.

        Returns:
        A tiny dict with aggregated counts (e.g., by event type) and totals.
        """
        counters: Counter[str] = Counter()
        total = 0

        for item in stream: # one-at-a-time; constant memory
            normalized = transform_fn(item)
            self._db.write(normalized)
            self._mq.publish(normalized)

            # small O(1) aggregation: count by a field if present
            event_type = str(normalized.get("type", "unknown"))
            counters[event_type] += 1
            total += 1


            if total % 1000 == 0:
                self._log.info("processed %s items", total)


        summary = {"total": total, "by_type": dict(counters)}
        self._log.info("done | %s", summary)
        return summary

if __name__ == "__main__":
    data = [
        {"foo": "bar"},
        {"baz": "qux"},
        {"invalid": "json"},
        {"foo": "bar"},
    ]

    def transform(item: Mapping[str, Any]) -> Mapping[str, Any]:
        return {"type": "test", "data": item}

    class DummyDBWriter(DBWriter):
        def write(self, item: Mapping[str, Any]) -> None:
            print("writing", item)

    class DummyMessageQueue(MessageQueue):
        def publish(self, message: Mapping[str, Any]) -> None:
            print("publishing", message)

    pipeline = DataPipeline(DummyDBWriter(), DummyMessageQueue())
    pipeline.run(data, transform)