"""
Multi-worker TCP client.

Starts W worker threads; each opens its own TCP connection, then sends N
timestamped messages separated by random inter-event times drawn from a
fixed, uniform or exponential distribution.

Usage:
    python tcp_timing_client.py 127.0.0.1 -w 3 -i 5 -d exponential -l 2 --verbose
"""

import argparse
import concurrent.futures
import time
from datetime import datetime
from socket import AF_INET, SOCK_STREAM, socket

import numpy as np


def generate_intervals(distribution, n, fixed=None, T=None, lambda_val=None):
    if distribution == "fixed":
        return np.full(n, fixed)
    if distribution == "uniform":
        return np.random.uniform(0, T, size=n)
    return np.random.exponential(1 / lambda_val, size=n)


# Worker: one TCP connection, N timestamped messages
def worker(worker_id, intervals, serverName, serverPort, verbose):
    clientSocket = socket(AF_INET, SOCK_STREAM)
    clientSocket.connect((serverName, serverPort))

    # Receive the greeting message from the server
    helloString = clientSocket.recv(1024).decode()
    if verbose:
        print(helloString)

    for t in intervals:
        time.sleep(float(t))
        t_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        clientSocket.send(f"worker {worker_id} -> {t_now}".encode())

        # Receive the uppercase response
        reply = clientSocket.recv(1024).decode()
        if verbose:
            print("From the server: " + reply)

    clientSocket.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Multi-worker TCP client.")
    parser.add_argument('server', type=str, help='server host name or IP address')
    parser.add_argument('-p', '--port', type=int, default=55000, help='server TCP port (default: 55000)')
    parser.add_argument("-w", "--workers", type=int, default=3, help="number of workers")
    parser.add_argument("-i", "--intervals", type=int, default=5, help="messages per worker")
    parser.add_argument("-d", "--distribution", choices=["fixed", "uniform", "exponential"], required=True)
    parser.add_argument("-f", "--fixed", type=float, help="interval for the fixed distribution (s)")
    parser.add_argument("-t", "--T", type=float, help="upper bound T of uniform(0, T) (s)")
    parser.add_argument("-l", "--lambda_val", type=float, help="rate lambda of the exponential distribution")
    parser.add_argument("--verbose", action="store_true", help="enable verbose output")
    args = parser.parse_args()

    if args.distribution == "fixed" and args.fixed is None:
        parser.error("fixed distribution requires --fixed")
    if args.distribution == "uniform" and args.T is None:
        parser.error("uniform distribution requires --T")
    if args.distribution == "exponential" and args.lambda_val is None:
        parser.error("exponential distribution requires --lambda_val")

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = []
        for worker_id in range(1, args.workers + 1):
            intervals = generate_intervals(args.distribution, args.intervals,
                                           args.fixed, args.T, args.lambda_val)
            if args.verbose:
                print(f"worker {worker_id} intervals: {np.round(intervals, 3)}")
            futures.append(executor.submit(worker, worker_id, intervals,
                                           args.server, args.port, args.verbose))
        for f in futures:
            f.result()   # wait for all workers and surface errors
