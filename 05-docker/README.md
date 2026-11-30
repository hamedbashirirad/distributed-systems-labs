# 05 · Docker

Containerise the REST API from lab 03 and publish it on Docker Hub.

```bash
# from the repository root
docker build -f 05-docker/Dockerfile -t <dockerhub-user>/rest-api:v1 03-rest-api
docker run --rm -p 5001:5001 <dockerhub-user>/rest-api:v1
curl localhost:5001/

docker login
docker push <dockerhub-user>/rest-api:v1
```

Notes:
- `python:3.11-slim` base keeps the image small. `requirements.txt` is copied and
  installed **before** the code, so dependency layers are cached between builds.
- `-p 5001:5001` maps the container port to the host. Without it the API is only
  reachable from inside the Docker network.
