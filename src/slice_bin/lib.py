import collections
import itertools
import sys
import typing
from collections.abc import Iterable, Iterator
from typing import Any, TextIO


def _retained_tail(
    lines: Iterable[str], size: int
) -> tuple[collections.deque[str], int]:
    """Return up to the last size lines and the total number read."""
    retained: collections.deque[str] = collections.deque()
    length = 0
    for length, line in enumerate(lines, 1):
        retained.append(line)
        if len(retained) > size:
            retained.popleft()
    return retained, length


def _exclude_tail(lines: Iterable[str], size: int) -> Iterator[str]:
    retained: collections.deque[str] = collections.deque()
    for line in lines:
        retained.append(line)
        if len(retained) > size:
            yield retained.popleft()


def _forward_slice(
    lines: Iterable[str], start: int, stop: int | None, step: int
) -> Iterator[str]:
    if stop is not None and start >= stop:
        return
    remaining = start
    for line in lines:
        if remaining:
            remaining -= 1
            continue
        yield line
        start += step
        if stop is not None and start >= stop:
            return
        remaining = step - 1


def iter_index(lines: Iterable[str], index: int) -> Iterator[str]:
    """Yield the selected line, or nothing if the index is out of range."""
    if index >= 0:
        yield from _forward_slice(lines, index, index + 1, 1)
    elif -index <= sys.maxsize:
        # A bounded deque evicts lines in C, but its size must fit in Py_ssize_t.
        tail_lines = collections.deque(lines, maxlen=-index)
        if len(tail_lines) == -index:
            yield tail_lines[0]
    else:
        retained, length = _retained_tail(lines, -index)
        if length >= -index:
            yield retained[0]


def iter_slice(lines: Iterable[str], selection: slice) -> Iterator[str]:
    """Yield lines using Python slice semantics, streaming where possible."""
    step = 1 if selection.step is None else selection.step
    if step == 0:
        raise ValueError("slice step cannot be zero")
    if step < 0:
        buffered = list(lines)
        for index in range(*selection.indices(len(buffered))):
            yield buffered[index]
        return

    start = 0 if selection.start is None else selection.start
    stop = selection.stop
    if start < 0:
        retained, length = _retained_tail(lines, -start)
        start, stop, step = selection.indices(length)
        offset = length - len(retained)
        yield from _forward_slice(retained, start - offset, stop - offset, step)
    elif stop is not None and stop < 0:
        yield from _forward_slice(_exclude_tail(lines, -stop), start, None, step)
    else:
        yield from _forward_slice(lines, start, stop, step)


def slice_with_list(inpt: TextIO, args: list[int | None]) -> None:
    if len(args) == 1:
        (index,) = args
        if index is None:
            raise ValueError("a line index must be an integer")
        sys.stdout.writelines(iter_index(inpt, index))
    elif len(args) in (2, 3):
        sys.stdout.writelines(iter_slice(inpt, slice(*args)))
    else:
        raise ValueError("expected an index or start:stop[:step]")


def consume(textio: Iterator[Any] | TextIO, n: int) -> None:
    for _ in range(n):
        next(textio, None)


def tail(textio: Iterable[str], n: int) -> Iterator[str]:
    return iter(collections.deque(textio, maxlen=n))


def nth(iterable, n, default=None):
    return next(itertools.islice(iterable, n, None), default)


def is_minus(n: int | None) -> typing.TypeGuard[int]:
    return n is not None and n < 0


def minus(a: int | None, b: int | None) -> int | None:
    if a is None or b is None:
        return None
    return a - b
