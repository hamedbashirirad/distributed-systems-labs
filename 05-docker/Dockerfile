# Container image for the REST API from 03-rest-api.
# Build from the repository root:
#   docker build -f 05-docker/Dockerfile -t <dockerhub-user>/rest-api:v1 03-rest-api
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY rest_api.py .
EXPOSE 5001
CMD ["python", "rest_api.py"]
