# 02 · Socket programming: concurrent TCP server

A TCP server that serves each client with a **new process**, a **new thread**, or
**iteratively**, plus a multi-worker client that sends timestamped messages at
random intervals. The server replies in uppercase and measures:

- average **connection** inter-arrival time (between new clients)
- average **data** inter-arrival time (between messages on the same connection)

```bash
pip install numpy

# terminal 1: server (proc | thr | iter)
python tcp_timing_server.py -m thr -v

# terminal 2: 3 workers, 5 messages each, exponential gaps with rate 2/s
python tcp_timing_client.py 127.0.0.1 -w 3 -i 5 -d exponential -l 2 --verbose

# CTRL+C on the server prints the averages
```

| Mode | PID / thread IDs | Notes |
|---|---|---|
| `thr` | same PID, different thread IDs | shared memory, cheap to create |
| `proc` | different PID per client | isolated memory; results are collected through a `multiprocessing.Manager` list |
| `iter` | one client at a time | other clients wait in the listen backlog |

> `proc` mode relies on `fork` to pass the socket to the child, so run it on Linux/macOS.
