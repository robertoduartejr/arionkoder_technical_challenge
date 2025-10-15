from __future__ import annotations

from typing import Callable, Generic, Iterable, Iterator, List, Tuple, TypeVar

T = TypeVar("T")
U = TypeVar("U")


class LazyCollection(Generic[T]):
    """Composable, lazy collection with map/filter/reduce and pagination helpers.

    Design:
    - Stores an underlying *iterable* and a pipeline of transformations.
    - Evaluates lazily when iterated, so memory scales with output, not input.
    - Supports chaining operations in a readable way.

    Public API (selected):
    - map(fn), filter(fn), reduce(fn, initial), chunk(size), paginate(page, size)
    - __iter__(): realize the pipeline lazily
    """

    def __init__(self, iterable: Iterable[T]):
        self._iterable = iterable
        self._pipeline: List[Callable[[Iterator], Iterator]] = []

    # Transformation builders
    def map(self, fn: Callable[[T], U]) -> "LazyCollection[U]":
        def _apply(it: Iterator[T]) -> Iterator[U]:
            for item in it:
                yield fn(item)

        self._pipeline.append(_apply)
        # type: ignore[return-value]
        return self  # allows chaining

    def filter(self, predicate: Callable[[T], bool]) -> "LazyCollection[T]":
        def _apply(it: Iterator[T]) -> Iterator[T]:
            for item in it:
                if predicate(item):
                    yield item

        self._pipeline.append(_apply)
        return self

    # Materialization helpers
    def reduce(self, fn: Callable[[U, T], U], initial: U) -> U:
        acc = initial
        for item in self:
            acc = fn(acc, item)
        return acc

    def chunk(self, size: int) -> "LazyCollection[Tuple[T, ...]]":
        if size <= 0:
            raise ValueError("chunk size must be > 0")

        def _apply(it: Iterator[T]) -> Iterator[Tuple[T, ...]]:
            buf: List[T] = []
            for item in it:
                buf.append(item)
                if len(buf) == size:
                    yield tuple(buf)
                    buf.clear()
            if buf:
                yield tuple(buf)

        # type: ignore[arg-type]
        self._pipeline.append(_apply)  # type: ignore
        # type: ignore[return-value]
        return self

    def paginate(self, page: int, size: int) -> "LazyCollection[T]":
        if page < 1:
            raise ValueError("page must be >= 1")
        if size <= 0:
            raise ValueError("size must be > 0")

        start = (page - 1) * size

        def _apply(it: Iterator[T]) -> Iterator[T]:
            # Drop until start
            for _ in range(start):
                try:
                    next(it)
                except StopIteration:
                    return
            # Yield up to size items
            for i, item in enumerate(it):
                if i >= size:
                    break
                yield item

        self._pipeline.append(_apply)
        return self

    # Core iteration
    def __iter__(self) -> Iterator[T]:
        it: Iterator = iter(self._iterable)
        for step in self._pipeline:
            it = step(it)
        # At this point, `it` is the fully composed lazy iterator chain
        yield from it

if __name__ == "__main__":
    def gen():
        for i in range(10):
            print(f"producing {i}")
            yield i


    pipeline = LazyCollection(gen()).map(lambda x: x * 2).filter(lambda x: x > 10)

    for item in pipeline:
        print(">>>", item)