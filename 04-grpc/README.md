# 04 · gRPC

The same timing-task service as lab 03, rebuilt with **gRPC + Protocol Buffers**.
The contract lives in [`timing.proto`](timing.proto): typed messages and five RPCs
(`GetAllTasks`, `CreateTask`, `GetTaskById`, `UpdateTask`, `DeleteTaskById`).

```bash
pip install grpcio grpcio-tools numpy
python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. timing.proto

python timing_server.py                                 # :50051

python timing_client.py add -d exponential -p 0.5 -t sleep
python timing_client.py get
python timing_client.py get -i <ID>                     # executes the task
python timing_client.py mod -i <ID> -t cpu
python timing_client.py del -i <ID>
```

The generated `timing_pb2*.py` files are not committed; regenerate them with the
command above. Errors use proper gRPC status codes (`INVALID_ARGUMENT`,
`NOT_FOUND`) through `context.abort()`.

**REST vs gRPC**

| | REST (lab 03) | gRPC |
|---|---|---|
| Transport | HTTP/1.1, JSON text | HTTP/2, binary Protobuf |
| Contract | implicit (docs) | explicit `.proto`, generated stubs |
| Typing | validated by hand | enforced by the schema |
| Style | resources + verbs | remote procedure calls |
