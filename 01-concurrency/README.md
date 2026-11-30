# 01 · Concurrency: threads vs processes

`concurrency.py` spawns **W workers**. Each one draws **N inter-event times** from a
fixed, uniform or exponential distribution, sleeps for each interval, and appends a
millisecond timestamp to a shared file. Afterwards the file is analysed and the
**average inter-event time** is reported overall and per worker.

| Mode | Implementation | Behaviour |
|---|---|---|
| `seq` | plain loop | workers run one after another, total time ≈ W × N × mean |
| `thread` | `ThreadPoolExecutor` | workers overlap, total time ≈ N × mean |
| `proc` | `ProcessPoolExecutor` | same overlap, but separate processes (own PID, own GIL) |

```bash
pip install numpy
python concurrency.py -w 3 -i 5 -d fixed -f 1 -p seq          # ~15 s
python concurrency.py -w 3 -i 5 -d fixed -f 1 -p thread       # ~5 s
python concurrency.py -w 4 -i 10 -d exponential -l 2 -p proc
```

What to expect:
- Per-worker average ≈ the distribution mean (fixed `f`, uniform `T/2`, exponential `1/λ`).
- With concurrent workers the overall average is much smaller (roughly mean / W),
  because events from different workers interleave in the same file. Example run
  (3 workers, fixed 0.3 s): per-worker 0.30 s, overall 0.30 s in `seq`, 0.09 s in `thread`.

**Key takeaway:** for I/O-bound or waiting work (here: `sleep`) threads are enough,
because the GIL is released while waiting. CPU-bound work needs processes for real
parallelism.
