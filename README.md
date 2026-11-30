# Distributed Systems Labs

Hands-on labs from the MSc **Distributed Systems** course, building up the stack
one layer at a time: from a Python thread to a monitored Kubernetes deployment.

The same small service, a **timing-task API** whose response time follows a
chosen statistical distribution, runs through several labs: as a raw TCP
server, a REST API, a gRPC service, a Docker image, and finally a Kubernetes
Deployment.

```
 01 Concurrency ─▶ 02 Sockets ─▶ 03 REST ─▶ 04 gRPC
                                   │
                                   ▼
                              05 Docker ─▶ 09 Kubernetes ─▶ 10 Helm + Prometheus/Grafana

 06 Overlay networks    07 NETCONF automation    08 OpenStack (IaaS via REST)
```

| # | Lab | What it shows | Stack |
|---|---|---|---|
| 01 | [Concurrency](01-concurrency) | sequential vs thread pool vs process pool; inter-event timing analysis | `concurrent.futures`, NumPy |
| 02 | [Sockets](02-sockets) | concurrent TCP server (process / thread / iterative) with inter-arrival measurements | `socket`, `multiprocessing` |
| 03 | [REST API](03-rest-api) | CRUD timing-task API with UUID resources and proper status codes | Flask |
| 04 | [gRPC](04-grpc) | the same service with a typed Protobuf contract and gRPC status codes | gRPC, Protocol Buffers |
| 05 | [Docker](05-docker) | containerising the API and publishing it on Docker Hub | Docker |
| 06 | [Overlay networks](06-overlay) | L2 tunnels between network namespaces: GRE, VXLAN, GRE-over-WireGuard | `iproute2`, WireGuard |
| 07 | [Network automation](07-network-automation) | candidate → validate → commit workflow on NETCONF devices | NETCONF, YANG, ncclient |
| 08 | [OpenStack](08-openstack) | network, subnet and VM via Keystone, Neutron and Nova REST APIs | OpenStack |
| 09 | [Kubernetes](09-kubernetes) | Deployment + Service + ConfigMap-injected configuration on k0s | Kubernetes (k0s) |
| 10 | [Observability](10-observability) | Helm charts, Prometheus metric types, Grafana dashboards | Helm, Prometheus, Grafana |

## Quick start

```bash
git clone https://github.com/<your-username>/distributed-systems-labs.git
cd distributed-systems-labs
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Each folder has its own README with commands and expected results. Labs 06–10
need Linux plus root access, Docker, an OpenStack deployment or a Kubernetes
cluster respectively.

## Things I learned along the way

- **Threads vs processes:** with the GIL, threads only help when work waits (I/O,
  sleep). CPU-bound work needs processes, and processes do not share memory, so
  results must come back through a `Manager`, a queue or pipes (see lab 02).
- **REST vs gRPC:** REST is easy to explore with `curl`. gRPC gives a strict
  contract, generated clients and compact binary messages over HTTP/2.
- **Overlays:** VXLAN and GRE TAP carry Ethernet frames over IP. WireGuard only
  carries IP, so a GRE TAP inside it is needed for Layer-2 bridging with encryption.
- **Automation:** NETCONF's candidate datastore makes changes atomic: stage,
  validate, then commit or discard.
- **Kubernetes:** ConfigMaps separate configuration from images, and Services give
  stable names to short-lived pods. In-memory state does not scale across
  replicas (see the note in lab 09).

## Acknowledgements

Lab assignments, the NETCONF lab environment and the Helm demo application were
provided by the course instructors at the University of Bologna. The code in
this repository is my own solution work. Course slides and handouts are not
included.

## License

[MIT](LICENSE)
