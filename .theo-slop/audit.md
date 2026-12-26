# Stage 1 audit

Full source and test review covers src/slice_bin/__init__.py, src/slice_bin/__main__.py, src/slice_bin/lib.py, tests/test_slice.py. The package initializer is empty. All 16 tests pass in each of ten runs. See baseline.json for wall times.

## 1. Redundant CLI wrappers

src/slice_bin/__main__.py:13-28

main1, main2 and main3 have no callers in the repository. Only main2 calls generator_start_stop. The installed entry point uses _write_output for index and slice dispatch.

## 2. Duplicate output dispatch

src/slice_bin/lib.py:81-90

slice_with_list repeats the index and slice writes in __main__._write_output. It also validates list arguments and has no internal callers. Preserve those validation semantics if shared dispatch is considered.

## 3. Unused public helpers

src/slice_bin/lib.py:93-113

consume, tail, nth, is_minus and minus have no repository callers. tail and nth use bounded Python APIs, so they cannot directly replace the paths tested with 10**40 bounds.

## 4. Help output errors escape handling

src/slice_bin/__main__.py:69-77

PYTHONPATH=src python -m slice_bin --help >/dev/full exits 120 with an interpreter shutdown OSError on this VM. README specifies exit 1 for output errors. Help returns before the guarded flush. Check both help flags against /dev/full and a closed pipe.

Findings 1 to 3 require external API review before removal. All names remain importable. See api-surface.before.txt for signatures.

Every test checks an observable result or guards input consumption. The unreachable yield in unread makes it a generator so the failure occurs on iteration. The subprocess helpers distinguish captured output from redirected descriptors with buffering enabled. The five-second limits are timeouts. There are no fixed sleeps or comments that merely repeat the code.
