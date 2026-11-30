"""
gRPC version of the timing-task service (see timing.proto).

Generate the stubs first:
    python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. timing.proto

Run:
    python timing_server.py
"""

import time
import uuid
from concurrent import futures

import grpc
import numpy as np

import timing_pb2
import timing_pb2_grpc

VALID_DISTR = {"deterministic", "uniform", "exponential"}
VALID_TASKS = {"sleep", "cpu"}
PORT = 50051


class TaskService(timing_pb2_grpc.TaskServiceServicer):
    """Manages task creation, retrieval (execution), update and deletion."""

    def __init__(self):
        # {"task_id": {"distr": ..., "param": ..., "task": ...}}
        self.tasks = {}

    def GetAllTasks(self, request, context):
        tasks_list = [
            timing_pb2.Task(id=task_id, distr=t["distr"], param=t["param"], task=t["task"])
            for task_id, t in self.tasks.items()
        ]
        return timing_pb2.TaskList(task=tasks_list)

    def CreateTask(self, request, context):
        # context.abort() ends the RPC with an error status and no message,
        # so the return type of every method stays correct.
        if request.distr not in VALID_DISTR:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT,
                          "Distribution should be deterministic, uniform or exponential")
        if request.task not in VALID_TASKS:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Task should be sleep or cpu")

        task_id = str(uuid.uuid4())
        self.tasks[task_id] = {"distr": request.distr, "param": request.param, "task": request.task}
        return timing_pb2.CreateTaskResponse(id=task_id, message="Task created successfully")

    def GetTaskById(self, request, context):
        """Execute the task (sleep or CPU burn) and return its definition."""
        task = self.tasks.get(request.id)
        if not task:
            context.abort(grpc.StatusCode.NOT_FOUND, f"Task with ID {request.id} not found")

        delay = self.generate_delay(task["distr"], task["param"])
        if task["task"] == "sleep":
            time.sleep(delay)
        else:
            self.cpu_task(delay)

        return timing_pb2.Task(id=request.id, distr=task["distr"],
                               param=task["param"], task=task["task"])

    def UpdateTask(self, request, context):
        """Update only the fields provided in the request."""
        task = self.tasks.get(request.id)
        if not task:
            context.abort(grpc.StatusCode.NOT_FOUND, f"Task with ID {request.id} not found")

        if request.distr and request.distr not in VALID_DISTR:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT,
                          "Distribution should be deterministic, uniform or exponential")
        if request.task and request.task not in VALID_TASKS:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Task should be sleep or cpu")

        if request.distr:
            task["distr"] = request.distr
        if request.param:
            task["param"] = request.param
        if request.task:
            task["task"] = request.task

        return timing_pb2.UpdateTaskResponse(message=f"Task with ID {request.id} updated successfully")

    def DeleteTaskById(self, request, context):
        if request.id not in self.tasks:
            context.abort(grpc.StatusCode.NOT_FOUND, f"Task with ID {request.id} not found")
        del self.tasks[request.id]
        return timing_pb2.UpdateTaskResponse(message=f"Task with ID {request.id} deleted successfully")

    @staticmethod
    def generate_delay(distr, param):
        if distr == "deterministic":
            return param
        if distr == "uniform":
            return np.random.uniform(0, param)
        return np.random.exponential(param)   # param = mean

    @staticmethod
    def cpu_task(interval):
        start_time = time.time()
        x = 1.0
        while time.time() - start_time < interval:
            x = (time.time() - start_time + 1.0) / 3.141592   # divide by Pi
            x = 3.141592 / x                                   # divide Pi by x
        return x


def serve():
    """Start the gRPC server with a thread pool of 10 workers."""
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    timing_pb2_grpc.add_TaskServiceServicer_to_server(TaskService(), server)
    server.add_insecure_port(f"[::]:{PORT}")
    server.start()
    print(f"Task Management gRPC Server is running on port {PORT}...")
    try:
        server.wait_for_termination()
    except KeyboardInterrupt:
        print("The server is terminating...")


if __name__ == "__main__":
    serve()
