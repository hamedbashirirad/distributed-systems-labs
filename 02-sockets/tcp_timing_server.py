"""
Concurrent TCP server that measures inter-arrival times.

Each client connection is served by a new process, a new thread, or
iteratively (one client at a time). The server echoes every message in
uppercase and, on CTRL+C, prints:
  * the average inter-arrival time between new connections
  * the average inter-arrival time between data messages (per connection)

Usage:
    python tcp_timing_server.py -m thr -v
    python tcp_timing_server.py -m proc -p 55000
"""

import argparse
import multiprocessing
import threading
import time
from os import getpid, getppid
from socket import AF_INET, SO_REUSEADDR, SOCK_STREAM, SOL_SOCKET, socket
from threading import get_native_id


# Worker: serve one client and record the gaps between its messages
def handleClient(conn, clientAddress, clientPort, verbose, all_data_times, lock):

    if verbose:
        print("[+] New server socket worker spawned for client " + clientAddress + ":" + str(clientPort))
        print("Thread ID: " + str(get_native_id()) + " - PID: " + str(getpid()) + " - PPID: " + str(getppid()))

    # Send a welcome message to the client
    conn.send("Welcome, I'm a server that converts sentences to uppercase. I'm ready!".encode())

    data_time = []
    previous_data_time = None

    # Wait for input from the client until the connection is closed
    while True:
        sentence_enc = conn.recv(1024)
        if not sentence_enc:
            break

        current_time = time.perf_counter()
        if previous_data_time is not None:
            data_time.append(int((current_time - previous_data_time) * 1000))
        previous_data_time = current_time

        sentence = sentence_enc.decode()
        if verbose:
            print("Sentence \"" + sentence + "\" received from " + clientAddress + ":" + str(clientPort))

        # Send the capitalised sentence back to the client
        conn.send(sentence.upper().encode())

    if verbose:
        print("[+] Closing connection from " + clientAddress + ":" + str(clientPort))
    conn.close()

    # Store this connection's measurements in the shared list.
    # In "proc" mode the list is a Manager proxy, so results from child
    # processes are visible to the parent (a plain global list would not be).
    with lock:
        all_data_times.extend(data_time)

    if verbose:
        print("Worker with ID = " + str(get_native_id()) + " is terminating")


def startTCPserver(serverAddress, serverPort, concurrencyMode, verbose):
    '''Launch TCP server in concurrent mode'''

    # Shared storage for data inter-arrival times
    if concurrencyMode == "proc":
        manager = multiprocessing.Manager()
        all_data_times, lock = manager.list(), manager.Lock()
    else:
        all_data_times, lock = [], threading.Lock()

    serverSocket = socket(AF_INET, SOCK_STREAM)
    serverSocket.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
    serverSocket.bind((serverAddress, serverPort))
    serverSocket.listen()
    print("The concurrent TCP server is ready to receive (PID = " + str(getpid()) + ")")

    connection_times = []
    previous_connection_time = None
    workers = []

    try:
        while True:
            # Blocking call: wait until a client connects
            connectionSocket, addr = serverSocket.accept()

            current_time = time.perf_counter()
            if previous_connection_time is not None:
                connection_times.append(int((current_time - previous_connection_time) * 1000))
            previous_connection_time = current_time

            worker_args = (connectionSocket, addr[0], addr[1], verbose, all_data_times, lock)

            # Spawn a new worker to handle the incoming connection
            if concurrencyMode == "proc":
                srv = multiprocessing.Process(target=handleClient, args=worker_args)
                srv.start()
                connectionSocket.close()   # the child process owns its copy now
                workers.append(srv)
            elif concurrencyMode == "thr":
                srv = threading.Thread(target=handleClient, args=worker_args)
                srv.start()
                workers.append(srv)
            else:  # iter
                handleClient(*worker_args)

    except KeyboardInterrupt:
        print("The server is terminating")
        serverSocket.close()

        for w in workers:
            w.join(timeout=1)

        if connection_times:
            print("Average connection inter-arrival time:",
                  int(sum(connection_times) / len(connection_times)), "ms")

        data = list(all_data_times)
        if data:
            print("Average data inter-arrival time:", int(sum(data) / len(data)), "ms")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Start a concurrent TCP server.")
    parser.add_argument('-p', '--port', type=int, default=55000, help='TCP port (default: 55000)')
    parser.add_argument('-a', '--address', type=str, default='', help='IP address to listen on (default: any)')
    parser.add_argument('-m', '--concurrency-mode', default='proc', choices=['proc', 'thr', 'iter'],
                        help='process, thread or iterative (default: proc)')
    parser.add_argument('-v', '--verbose', action='store_true', help='enable verbose mode')
    args = parser.parse_args()
    print(f"Parsed CLI arguments: {vars(args)}")

    startTCPserver(args.address, args.port, args.concurrency_mode, args.verbose)
