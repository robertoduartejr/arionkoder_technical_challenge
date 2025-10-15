from __future__ import annotations

import json
from typing import Any, Iterable, Iterator


def iter_webhook_lines(source: Iterable[str]) -> Iterator[str]:
    """Yield raw JSON lines coming from a webhook-like source.

    This function treats `source` as an iterable of text lines (e.g.,
    Flask request.stream, file-like object, or a queue consumer). It does
    zero buffering other than one line at a time to keep memory constant.
    """
    for line in source:
        line = line.strip()
        if line:
            yield line


def parse_json(lines: Iterable[str]) -> Iterator[dict[str, Any]]:
    """Parse JSON objects line by line lazily.

    Invalid JSON lines are skipped rather than breaking the stream. This is a
    pragmatic choice for resilient pipelines that handle imperfect inputs.
    """
    for raw in lines:
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue
        else:
            if isinstance(obj, dict):
                yield obj

if __name__ == "__main__":
    lines = [
        '{"foo": "bar"}',
        "test",
        '{"baz": "qux"}',
        '{"invalid": "json',
        '{"foo": "bar"}',
    ]

    for record in parse_json(iter_webhook_lines(lines)):
        print("---")
        print(record)