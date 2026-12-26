# Independent disproof at c400a5cee8fec8341b6100b8fcdba58cf0469897

Two survived, one was disproved and two were vetoed. The count includes
the separate performance lead alongside the four numbered audit findings.

I read all six Stage 1 files, both implementation modules, the empty
initializer, tests, README, packaging, CI and action lock. On CPython
3.12.14 all 16 tests passed with
`PYTHONPATH=src python -m unittest discover -s tests`.

## 1. CLI wrappers | vetoed

The Poetry script and module execution call main. A source and test search
found only main2 calling generator_start_stop among the four names at
__main__.py lines 13-28. All four are directly importable and listed in
the API snapshot. On two lines a and b, main1([None]) selected a,
main2([1, None]) selected b and main3([None, None, -1]) reversed them.
Keep the signatures and behavior. Repository searches cannot exclude
external callers.

## 2. Output dispatch | disproved

The overlap at lib.py lines 81-90 is two writelines calls. The CLI passes
a parsed integer or slice to _write_output. I called slice_with_list
directly and confirmed that [None] raises the integer error while [] and
four arguments raise the arity error. Even main1 handles [None] differently.
Both dispatchers already share iter_index and iter_slice. No bug or
measured gain justifies extracting more code. Preserve the public function.

## 3. Library helpers | vetoed

No local callers or restrictive __all__ were found. All five names at
lib.py lines 93-113 were available via a wildcard import. I verified
consume advanced an iterator, tail returned the last two elements, nth
returned a supplied default, is_minus accepted -1 and minus propagated
None. Preserve the TypeGuard and other signatures. The bounded deque and
islice APIs cannot replace arbitrary-size index handling unconditionally.

## 4. Help output failures | survived

README promises status 1 on output failure and silence on a closed pipe.
Both help flags return before the guarded writes and flush in main.
test_help captures successful output only. The redirected tests always
pass the expression `:`.

I ran `python -m slice_bin` with each argument below, feeding one line
and redirecting stdout to /dev/full or the writer of os.pipe() after
closing its reader. I cleared PYTHONUNBUFFERED and repeated with -u.

| Argument | Mode | /dev/full | Closed pipe |
| --- | --- | --- | --- |
| -h and --help | buffered | 120, shutdown OSError | 120, shutdown BrokenPipeError |
| -h and --help | -u | 1, traceback | 1, traceback |
| : | both | 1, one slice diagnostic | 1, silent |

Guard both the help writes and explicit flush. Check both flags against
the control behavior while retaining successful help text and status 0.

## 10wh-1. Negative index | survived within measured scope

I repeated the 10wh.md StringIO workload with 12 pairs alternating AB
and BA, starting with the original iter_index. Both generators received
-100003. The candidate computed n = -index, delegated above sys.maxsize
to the original and otherwise yielded the first item of deque(lines,
maxlen=n) only when full. I timed list consumption with perf_counter_ns
after rewind and checked the selected b line including its newline.
The median paired ratio was 2.93x and minimum 2.57x across two million
short lines per scan. Raw pairs are in disproof.json. This measures only
the library workload. CLI and disk performance remain unmeasured.

The guarded candidate matched iter_index on 500 one-shot inputs covering
lengths 0 through 19 and magnitudes 1 through 22, sys.maxsize,
sys.maxsize + 1 and 10**40. Unguarded maxlen at sys.maxsize + 1 raised
OverflowError. Keep the fallback, forward streaming and the total length
used by iter_slice for negative starts.

## Tests and CI

The five-second subprocess limits are timeouts. There are no victim
sleeps to shorten. The unread generator guard needs its yield. No test
speedup was verified. The single CI job runs each check once and both
action tags match actions.lock. No measured cache benefit or workflow
change warrants a lock update.
