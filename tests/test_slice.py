import itertools
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import IO

from slice_bin.lib import iter_index, iter_slice


class SliceTests(unittest.TestCase):
    def test_slices_match_python_lists(self):
        huge = 10**40
        bounds = (None, -huge, -10, -3, -1, 0, 1, 3, 10, huge)
        steps = (None, -huge, -3, -1, 1, 2, 3, huge)
        for length in (0, 1, 5, 9):
            lines = [f"{number}\n" for number in range(length)]
            for start, stop, step in itertools.product(bounds, bounds, steps):
                selection = slice(start, stop, step)
                with self.subTest(length=length, selection=selection):
                    self.assertEqual(
                        list(iter_slice(iter(lines), selection)), lines[selection]
                    )

    def test_indices_match_python_except_missing_lines(self):
        lines = ["first\n", "\n", "last"]
        huge = (-(10**40), -sys.maxsize - 1, -sys.maxsize, 10**40)
        for index in (*huge, -4, -3, -1, 0, 1, 2, 3):
            with self.subTest(index=index):
                try:
                    expected = [lines[index]]
                except IndexError:
                    expected = []
                self.assertEqual(list(iter_index(iter(lines), index)), expected)

    def test_empty_slice_does_not_read_input(self):
        def unread():
            self.fail("an empty slice should not read input")
            yield ""

        self.assertEqual(list(iter_slice(unread(), slice(None, 0))), [])
        self.assertEqual(list(iter_slice(unread(), slice(5, 2, 1))), [])
        with self.assertRaisesRegex(ValueError, "step cannot be zero"):
            list(iter_slice(unread(), slice(None, None, 0)))

    def test_finite_forward_slice_does_not_read_past_last_match(self):
        def guarded():
            yield from ("zero", "one", "two", "three")
            self.fail("input was read past the last selected line")

        self.assertEqual(list(iter_slice(guarded(), slice(1, 5, 2))), ["one", "three"])
        self.assertEqual(list(iter_index(guarded(), 3)), ["three"])

    def test_negative_stop_streams_with_a_delay(self):
        source = map(str, itertools.count())
        selected = iter_slice(source, slice(1, -2, 3))
        self.assertEqual(list(itertools.islice(selected, 3)), ["1", "4", "7"])
        self.assertEqual(next(source), "10")


class CommandLineTests(unittest.TestCase):
    @staticmethod
    def run_slice(*args: str, stdin: bytes = b"") -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-m", "slice_bin", *args],
            input=stdin,
            capture_output=True,
            check=False,
            timeout=5,
        )

    @staticmethod
    def run_slice_to(
        output: IO[bytes] | int,
        stdin: bytes = b"",
        argument: str = ":",
        unbuffered: bool = False,
    ) -> subprocess.CompletedProcess:
        environment = os.environ.copy()
        environment.pop("PYTHONUNBUFFERED", None)
        if unbuffered:
            environment["PYTHONUNBUFFERED"] = "1"
        return subprocess.run(
            [sys.executable, "-m", "slice_bin", argument],
            input=stdin,
            stdout=output,
            stderr=subprocess.PIPE,
            env=environment,
            check=False,
            timeout=5,
        )

    def test_stdin_examples_and_line_endings(self):
        cases = {
            "1": b"\n",
            "-1": b"last",
            "-4": b"",
            "1:0": b"",
            "-2:": b"\nlast",
            "2:0:-1": b"last\n",
            "[1::2]": b"\n",
            " [ -3 : : 2 ] ": b"first\nlast",
            ":": b"first\n\nlast",
        }
        for expression, expected in cases.items():
            with self.subTest(expression=expression):
                result = self.run_slice(expression, stdin=b"first\n\nlast")
                self.assertEqual(
                    (result.returncode, result.stdout, result.stderr),
                    (0, expected, b""),
                )

    def test_read_utf8_file_and_keep_line_endings(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input with spaces.txt"
            path.write_bytes("café\r\nblank follows\r\n\r\nlast".encode())
            result = self.run_slice("[::2]", str(path), stdin=b"unused\n")

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "café\r\n\r\n".encode())
        self.assertEqual(result.stderr, b"")

    def test_file_and_stdin_split_only_at_newlines(self):
        content = b"10%\r100%\r\ndone\n"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "progress.txt"
            path.write_bytes(content)
            for expression, expected in (("0", b"10%\r100%\r\n"), ("1:", b"done\n")):
                with self.subTest(expression=expression):
                    from_file = self.run_slice(expression, str(path))
                    from_stdin = self.run_slice(expression, stdin=content)
                    self.assertEqual(from_file.stdout, expected)
                    self.assertEqual(from_stdin.stdout, expected)

    def test_closed_output_pipe_is_silent(self):
        for count in (1, 100_000):
            with self.subTest(count=count):
                reader, writer = os.pipe()
                os.close(reader)
                try:
                    result = self.run_slice_to(writer, stdin=b"line\n" * count)
                finally:
                    os.close(writer)
                self.assertEqual((result.returncode, result.stderr), (1, b""))

    @unittest.skipUnless(os.path.exists("/dev/full"), "requires /dev/full")
    def test_output_error_has_a_clean_diagnostic(self):
        for count in (1, 100_000):
            with self.subTest(count=count), open("/dev/full", "wb") as output:
                result = self.run_slice_to(output, stdin=b"line\n" * count)
                self.assertEqual(result.returncode, 1)
                self.assertRegex(result.stderr, rb"\Aslice: [^\n]+\n\Z")

    def test_help_to_closed_pipe_is_silent(self):
        for option, unbuffered in itertools.product(("-h", "--help"), (False, True)):
            with self.subTest(option=option, unbuffered=unbuffered):
                reader, writer = os.pipe()
                os.close(reader)
                try:
                    result = self.run_slice_to(
                        writer, argument=option, unbuffered=unbuffered
                    )
                finally:
                    os.close(writer)
                self.assertEqual((result.returncode, result.stderr), (1, b""))

    @unittest.skipUnless(os.path.exists("/dev/full"), "requires /dev/full")
    def test_help_output_error_has_a_clean_diagnostic(self):
        for option, unbuffered in itertools.product(("-h", "--help"), (False, True)):
            with (
                self.subTest(option=option, unbuffered=unbuffered),
                open("/dev/full", "wb") as output,
            ):
                result = self.run_slice_to(
                    output, argument=option, unbuffered=unbuffered
                )
                self.assertEqual(result.returncode, 1)
                self.assertRegex(result.stderr, rb"\Aslice: [^\n]+\n\Z")

    def test_lines_before_a_decoding_error_are_written(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "malformed.txt"
            path.write_bytes(b"line\n" * 10_000 + b"\xff")
            result = self.run_slice(":", str(path))
        self.assertEqual(result.returncode, 1)
        self.assertTrue(result.stdout.startswith(b"line\n"))
        self.assertRegex(result.stderr, rb"\Aslice: [^\n]+\n\Z")

    def test_dash_means_standard_input(self):
        result = self.run_slice("-1", "-", stdin=b"one\ntwo")
        self.assertEqual(
            (result.returncode, result.stdout, result.stderr), (0, b"two", b"")
        )

    def test_missing_file_has_a_clean_diagnostic(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.txt"
            result = self.run_slice(":", str(path))
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"missing.txt", result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)
        self.assertEqual(result.stdout, b"")

    def test_invalid_utf8_file_has_a_clean_diagnostic(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "malformed.txt"
            path.write_bytes(b"\xff")
            result = self.run_slice(":", str(path))
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"utf-8", result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)
        self.assertEqual(result.stdout, b"")

    def test_invalid_usage_has_clean_diagnostics(self):
        cases = [
            ((), b"Usage:"),
            ((":", "-", "extra"), b"Usage:"),
            (("",), b"must be integers"),
            (("[]",), b"must be integers"),
            (("3:no",), b"must be integers"),
            (("1:2:3:4",), b"expected an index or"),
            (("[:-1:0]",), b"step cannot be zero"),
        ]
        for args, expected in cases:
            with self.subTest(args=args):
                result = self.run_slice(*args)
                self.assertEqual(result.returncode, 2)
                self.assertIn(expected, result.stderr)
                self.assertNotIn(b"Traceback", result.stderr)
                self.assertEqual(result.stdout, b"")

    def test_help(self):
        for option in ("-h", "--help"):
            with self.subTest(option=option):
                result = self.run_slice(option)
                self.assertEqual(result.returncode, 0)
                self.assertIn(b"Usage: slice EXPRESSION [FILE]", result.stdout)
                self.assertEqual(result.stderr, b"")


if __name__ == "__main__":
    unittest.main()
