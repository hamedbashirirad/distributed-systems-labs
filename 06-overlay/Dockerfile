# Container with the tools needed by overlay.py.
# Run privileged with host networking so it can create namespaces/interfaces:
#   docker build -t overlay-lab .
#   docker run --rm --privileged --network host overlay-lab python overlay.py -p H1 -t H2 -m wg
FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends \
        sudo iproute2 iputils-ping wireguard-tools \
    && rm -rf /var/lib/apt/lists/*
COPY overlay.py .
CMD ["python", "overlay.py", "-p", "H1", "-t", "H2", "-m", "vxlan"]
