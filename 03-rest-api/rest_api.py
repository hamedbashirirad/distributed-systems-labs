"""
RESTful "timing task" API (Flask).

A task describes a workload ("sleep" or "cpu") whose duration is drawn from
a distribution (deterministic, uniform or exponential). GET on a task
executes it, so the response time follows the chosen distribution.

Endpoints (base: /time/v1):
    GET    /tasks           list all tasks
    POST   /tasks           create a task      {"distr", "param", "task"}
    GET    /tasks/<id>      execute and return a task
    PUT    /tasks/<id>      replace a task
    DELETE /tasks/<id>      delete a task

Preconfigured tasks are loaded at start-up from a JSON file if it exists
(path from $TASKS_CONFIG, default /etc/my_res.json). In Kubernetes the file
is mounted from a ConfigMap.
"""

import json
import os
import time
import uuid

import numpy as np
from flask import Flask, jsonify, request

app = Flask(__name__)

CONFIG_FILE = os.environ.get("TASKS_CONFIG", "/etc/my_res.json")
VALID_DISTR = {"deterministic", "uniform", "exponential"}
VALID_TASKS = {"sleep", "cpu"}

tasks = {"tasks": []}

# Load preconfigured tasks (e.g. from a Kubernetes ConfigMap)
if os.path.exists(CONFIG_FILE):
    try:
        with open(CONFIG_FILE, "r") as f:
            tasks = json.load(f)
        print("Loaded tasks from config file:", tasks)
    except (OSError, json.JSONDecodeError) as e:
        print("Error reading config file:", e)
else:
    print("Config file not found, starting with empty tasks.")


# Generate a unique UUID4
def generate_uuid():
    return str(uuid.uuid4())


def validate(distr, param, task):
    """Return an error message, or None if the task definition is valid."""
    if not distr or not param or not task:
        return "Missing required fields (distr, param, task)"
    if distr not in VALID_DISTR:
        return f"Invalid distribution, use one of {sorted(VALID_DISTR)}"
    if task not in VALID_TASKS:
        return f"Invalid task type, use one of {sorted(VALID_TASKS)}"
    return None


def draw_interval(task):
    """Draw the task duration (seconds) from its distribution."""
    if task["distr"] == "deterministic":
        return float(task["param"]["time"])
    if task["distr"] == "uniform":
        return np.random.uniform(0, float(task["param"]["T"]))
    return np.random.exponential(float(task["param"]["mean"]))


def cpu_burn(interval):
    """Busy loop for `interval` seconds."""
    start_time = time.time()
    x = 1.0
    while time.time() - start_time < interval:
        x = (time.time() - start_time + 1.0) / 3.141592   # divide by Pi
        x = 3.141592 / x                                   # divide Pi by x
    return x


# List all tasks
@app.route('/time/v1/tasks', methods=['GET'])
def get_all_tasks():
    return jsonify(tasks), 200


# Create a new task
@app.route('/time/v1/tasks', methods=['POST'])
def create_task():
    if not request.is_json:
        return "Request must be JSON\n", 415

    data = request.get_json()
    distr, param, task = data.get('distr'), data.get('param'), data.get('task')

    error = validate(distr, param, task)
    if error:
        return error + "\n", 400

    task_id = generate_uuid()
    tasks['tasks'].append({'id': task_id, 'distr': distr, 'param': param, 'task': task})
    return f"Task created successfully! ID: {task_id}, Distribution: {distr}, Parameter: {param}, Task: {task}\n", 201


# Execute and return a task by ID
@app.route('/time/v1/tasks/<string:task_id>', methods=['GET'])
def get_task_by_id(task_id):
    for task in tasks['tasks']:
        if task.get('id') == task_id:
            try:
                interval = draw_interval(task)
            except (KeyError, TypeError, ValueError):
                return "Invalid task parameters\n", 400

            if task["task"] == "sleep":
                time.sleep(interval)
            elif task["task"] == "cpu":
                cpu_burn(interval)
            else:
                return "Invalid task type\n", 400

            return jsonify(task), 200

    return f"Task with ID {task_id} not found\n", 404


# Delete a task
@app.route('/time/v1/tasks/<string:task_id>', methods=['DELETE'])
def delete_task_by_id(task_id):
    for i, task in enumerate(tasks['tasks']):
        if task.get('id') == task_id:
            del tasks['tasks'][i]
            return f"Task with ID {task_id} deleted successfully\n", 200
    return f"Task with ID {task_id} not found\n", 404


# Replace a task
@app.route('/time/v1/tasks/<string:task_id>', methods=['PUT'])
def update_task_by_id(task_id):
    if not request.is_json:
        return "Request must be JSON\n", 415

    data = request.get_json()
    distr, param, task = data.get('distr'), data.get('param'), data.get('task')

    error = validate(distr, param, task)
    if error:
        return error + "\n", 400

    for task_item in tasks['tasks']:
        if task_item.get('id') == task_id:
            task_item.update({'distr': distr, 'param': param, 'task': task})
            return f"Task updated successfully! ID: {task_id}, Distribution: {distr}, Parameter: {param}, Task: {task}\n", 200

    return f"Task with ID {task_id} not found\n", 404


@app.route("/")
def welcome():
    return "<h1>The server is up and running!</h1>\n"


if __name__ == '__main__':
    print("Starting REST API server on port 5001...")
    app.run(host="0.0.0.0", port=5001, debug=False, threaded=True)
