"""
Concurrency simulation: sequential vs threads vs processes.

Spawns W workers. Each worker generates N random inter-event times from a
statistical distribution (fixed, uniform or exponential), sleeps for each
interval and appends a millisecond timestamp to a shared output file.
When all workers finish, the file is analysed and the average inter-event
time is reported overall and per worker.

Examples:
    python concurrency.py -w 3 -i 5 -d fixed -f 1 -p thread
    python concurrency.py -w 4 -i 10 -d uniform -t 2 -p proc
    python concurrency.py -w 3 -i 5 -d exponential -l 2 -p seq
"""

import argparse
import concurrent.futures               # Provides thread and process pool executors
from collections import defaultdict     # Simplifies grouping events
from datetime import datetime
import time

import numpy as np

TS_FORMAT = "%Y-%m-%d %H:%M:%S.%f"


# Generate the N inter-event times of one worker
def generate_intervals(distribution, n, fixed=None, T=None, lambda_val=None):
    if distribution == "fixed":
        return np.full(n, fixed)
    if distribution == "uniform":
        return np.random.uniform(0, T, size=n)
    return np.random.exponential(1 / lambda_val, size=n)


# Worker task: sleep for each interval, then write the current timestamp
def worker(worker_id, file_name, intervals):
    for t in intervals:
        time.sleep(float(t))
        t_now = datetime.now().strftime(TS_FORMAT)[:-3]
        with open(file_name, "a", encoding="utf-8") as f:
            print(f"worker {worker_id} -> {t_now}", flush=True)  # immediate output visibility
            f.write(f"worker {worker_id} -> {t_now}\n")


# Run all workers with the chosen processing mode
def run_workers(mode, file_name, intervals_per_worker):
    print("-" * 50)
    print(f"Processing mode: {mode}")

    if mode == "seq":
        for worker_id, intervals in intervals_per_worker.items():
            worker(worker_id, file_name, intervals)
        return

    Executor = (concurrent.futures.ThreadPoolExecutor if mode == "thread"
                else concurrent.futures.ProcessPoolExecutor)
    with Executor(max_workers=len(intervals_per_worker)) as executor:
        futures = [executor.submit(worker, worker_id, file_name, intervals)
                   for worker_id, intervals in intervals_per_worker.items()]
        for f in futures:
            f.result()      # wait for completion and re-raise worker errors


# Analyse the output file
def analysis(file_name, report_file="analysis.txt"):
    events = []
    with open(file_name, "r", encoding="utf-8") as f:
        for line in f:
            left, right = line.strip().split("->")
            worker_id = int(left.strip().split()[1])
            timestamp = datetime.strptime(right.strip(), TS_FORMAT)
            events.append((worker_id, timestamp))
    events.sort(key=lambda e: e[1])

    lines = [f"{file_name}"]

    # Overall average: mean gap between consecutive events of any worker
    gaps = [(events[i][1] - events[i - 1][1]).total_seconds() for i in range(1, len(events))]
    overall_avg = sum(gaps) / len(gaps) if gaps else 0.0
    lines.append(f"  Overall average inter-event time: {overall_avg:.3f} s")

    # Per-worker average
    worker_times = defaultdict(list)
    for worker_id, ts in events:
        worker_times[worker_id].append(ts)

    for worker_id in sorted(worker_times):
        timestamps = worker_times[worker_id]
        if len(timestamps) < 2:
            continue
        dt = (timestamps[-1] - timestamps[0]).total_seconds()
        avg = dt / (len(timestamps) - 1)
        lines.append(f"    Worker {worker_id} average inter-event time: {avg:.3f} s")

    print("*" * 50)
    print("\n".join(lines))
    with open(report_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Concurrency simulation")
    parser.add_argument("-w", "--workers", type=int, default=3, help="number of workers")
    parser.add_argument("-i", "--intervals", type=int, default=5, help="events per worker")
    parser.add_argument("-d", "--distribution", choices=["fixed", "uniform", "exponential"],
                        required=True, help="inter-event time distribution")
    parser.add_argument("-p", "--processing", choices=["seq", "thread", "proc"],
                        required=True, help="sequential, thread pool or process pool")
    parser.add_argument("-f", "--fixed", type=float, help="interval for the fixed distribution (s)")
    parser.add_argument("-t", "--T", type=float, help="upper bound T of uniform(0, T) (s)")
    parser.add_argument("-l", "--lambda_val", type=float, help="rate lambda of the exponential distribution")
    parser.add_argument("-o", "--output", type=str, help="output file name")
    args = parser.parse_args()

    if args.distribution == "fixed" and args.fixed is None:
        parser.error("fixed distribution requires --fixed")
    if args.distribution == "uniform" and args.T is None:
        parser.error("uniform distribution requires --T")
    if args.distribution == "exponential" and args.lambda_val is None:
        parser.error("exponential distribution requires --lambda_val")

    # Each worker generates its own sequence of N intervals
    intervals_per_worker = {
        w: generate_intervals(args.distribution, args.intervals,
                              args.fixed, args.T, args.lambda_val)
        for w in range(1, args.workers + 1)
    }
    for w, iv in intervals_per_worker.items():
        print(f"worker {w} intervals: {np.round(iv, 3)}")

    file_name = args.output or f"{args.workers}W-{args.intervals}I-{args.distribution}-{args.processing}.txt"
    open(file_name, "w").close()   # clear previous output

    start = time.perf_counter()
    run_workers(args.processing, file_name, intervals_per_worker)
    print(f"Total execution time: {time.perf_counter() - start:.3f} s")

    analysis(file_name)
