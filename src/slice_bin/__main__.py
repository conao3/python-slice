import os
import sys
from collections.abc import Callable, Iterable, Iterator, Sequence
from typing import TextIO

from . import lib


def usage(file: TextIO | None = None) -> None:
    print("Usage: slice EXPRESSION [FILE]", file=file)


def generator_start_stop(
    inpt: Iterable[str], start_: int | None, stop_: int | None
) -> Iterator[str]:
    return lib.iter_slice(inpt, slice(start_, stop_))


def main1(inpt: TextIO, args: list[int | None]) -> None:
    sys.stdout.writelines(lib.iter_index(inpt, args[0] or 0))


def main2(inpt: TextIO, args: list[int | None]) -> None:
    sys.stdout.writelines(generator_start_stop(inpt, args[0], args[1]))


def main3(inpt: TextIO, args: list[int | None]) -> None:
    sys.stdout.writelines(lib.iter_slice(inpt, slice(*args)))


def _parse_expression(expression: str) -> int | slice:
    expression = expression.strip()
    if expression.startswith("[") and expression.endswith("]"):
        expression = expression[1:-1].strip()

    fields = expression.split(":")
    if len(fields) > 3:
        raise ValueError("expected an index or start:stop[:step]")

    try:
        if len(fields) == 1:
            return int(fields[0])
        selection = slice(*(int(field) if field.strip() else None for field in fields))
    except ValueError:
        raise ValueError("index, start, stop, and step must be integers") from None
    if selection.step == 0:
        raise ValueError("slice step cannot be zero")
    return selection


def _write_output(lines: Iterable[str], selection: int | slice) -> None:
    if isinstance(selection, int):
        sys.stdout.writelines(lib.iter_index(lines, selection))
    else:
        sys.stdout.writelines(lib.iter_slice(lines, selection))


def _finish_output() -> None:
    """Flush pending output, discarding it if standard output cannot take it."""
    try:
        sys.stdout.flush()
    except OSError:
        # Keep the interpreter from flushing to the broken output again at exit.
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
        os.close(devnull)


def _guard_output(write: Callable[[], None]) -> int:
    """Run write and return the exit status, reporting any I/O error."""
    try:
        write()
    except BrokenPipeError:
        _finish_output()
        return 1
    except (OSError, UnicodeError) as error:
        print(f"slice: {error}", file=sys.stderr)
        _finish_output()
        return 1
    return 0


def _write_help() -> None:
    usage()
    print("Select lines by zero-based index or start:stop[:step].")
    print(
        "Read UTF-8 from FILE, or use standard input when FILE is omitted or '-'.",
        flush=True,
    )


def _write_selection(filename: str, selection: int | slice) -> None:
    if filename == "-":
        _write_output(sys.stdin, selection)
    else:
        with open(filename, encoding="utf-8", newline="\n") as lines:
            _write_output(lines, selection)
    sys.stdout.flush()


def main(argv: Sequence[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) == 1 and args[0] in ("-h", "--help"):
        return _guard_output(_write_help)

    if not 1 <= len(args) <= 2:
        usage(sys.stderr)
        return 2

    try:
        selection = _parse_expression(args[0])
    except ValueError as error:
        print(f"slice: {error}", file=sys.stderr)
        return 2

    filename = args[1] if len(args) == 2 else "-"
    return _guard_output(lambda: _write_selection(filename, selection))


if __name__ == "__main__":
    sys.exit(main())
