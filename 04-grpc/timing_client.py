"""
Command-line gRPC client for the timing-task service.

Examples:
    python timing_client.py add -d exponential -p 0.5 -t sleep
    python timing_client.py get
    python timing_client.py get -i <ID>
    python timing_client.py mod -i <ID> -t cpu
    python timing_client.py del -i <ID>

Server address: --server (default: $GRPC_SERVER or localhost:50051)
"""

import argparse
import os

import grpc

import timing_pb2
import timing_pb2_grpc


def run_client(stub, action, task_distr, task_param, task_task, task_id):

    if action == "add":
        response = stub.CreateTask(timing_pb2.CreateTaskRequest(
            distr=task_distr, param=task_param, task=task_task))
        print(f"{response.message} - ID = {response.id}")

    elif action == "get":
        if task_id:
            task = stub.GetTaskById(timing_pb2.TaskIdRequest(id=task_id))
            print(f"Task: ID={task.id}, Distribution={task.distr}, Parameter={task.param}, Task={task.task}")
        else:
            task_list = stub.GetAllTasks(timing_pb2.Empty())
            print("List of retrieved tasks:\n")
            for task in task_list.task:
                print(f"ID: {task.id}, Distribution={task.distr}, Parameter={task.param}, Task={task.task}")
            print(f"\n{len(task_list.task)} tasks retrieved")

    elif action == "mod":
        response = stub.UpdateTask(timing_pb2.Task(
            id=task_id, distr=task_distr or "", param=task_param or 0.0, task=task_task or ""))
        print(response.message)

    elif action == "del":
        response = stub.DeleteTaskById(timing_pb2.TaskIdRequest(id=task_id))
        print(response.message)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="gRPC-based task management client.")
    parser.add_argument('action', choices=['add', 'del', 'mod', 'get'], help='action to execute')
    parser.add_argument('-d', '--distr', type=str, help='deterministic, uniform or exponential')
    parser.add_argument('-p', '--param', type=float, help='time (deterministic), T (uniform) or mean (exponential)')
    parser.add_argument('-t', '--task', type=str, help='sleep or cpu')
    parser.add_argument('-i', '--id', type=str, help='task ID')
    parser.add_argument('--server', default=os.environ.get("GRPC_SERVER", "localhost:50051"),
                        help='server address host:port')
    args = parser.parse_args()

    if args.action == "add" and (args.distr is None or args.param is None or args.task is None):
        parser.error("--distr, --param and --task are required when adding a task.")
    if args.action in ("del", "mod") and args.id is None:
        parser.error("--id is required for del and mod.")

    with grpc.insecure_channel(args.server) as channel:
        stub = timing_pb2_grpc.TaskServiceStub(channel)
        try:
            run_client(stub, args.action, args.distr, args.param, args.task, args.id)
        except grpc.RpcError as e:
            print(f"Error: {e.code().name} - {e.details()}")
