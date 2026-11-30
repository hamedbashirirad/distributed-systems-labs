# 10 · Advanced Kubernetes: Helm & observability

Notes from the advanced Kubernetes lab. The charts and the demo application were
provided by the course, so this folder documents what was deployed and learned
rather than duplicating their code.

## Helm
- A chart = templates + `values.yaml`. `{{ .Values.customText }}` is filled at install time.
- A minimal Nginx chart (ConfigMap with the HTML, Deployment, Service) was installed
  with an overridden value:
  ```bash
  helm install ciao-app ./chart --set customText="ciao!" -n ciao-app --create-namespace
  ```
- Upgrades and rollbacks are versioned releases (`helm upgrade`, `helm rollback`).

## Telemetry: Prometheus + Grafana
Pipeline: **application → `/metrics` → Prometheus (pull, time series) → Grafana**

A demo application instrumented with `prometheus_client` was deployed with Helm:
```bash
helm install assignment-app oci://ghcr.io/unusualfor/demo-app -n assignment --create-namespace
kubectl get svc -n assignment demo-app
curl http://<cluster-ip>:8000/metrics
```

It exposes the three Prometheus metric types:

| Metric | Type | Meaning |
|---|---|---|
| `demo_app_requests_total` | Counter | total requests, only goes up; use `rate()` |
| `demo_app_request_latency_seconds` | Histogram | latency distribution in buckets |
| `demo_app_memory_usage_mb` | Gauge | current value, can go up and down |

Reading the histogram from a real scrape: 296 requests with `_sum` = 163.4 s, so the
**mean latency is about 0.55 s**, which matches the app's uniform(0.1, 1.0) s delay.
138 requests (47%) fell in the `le="0.5"` bucket.

Useful PromQL:
```promql
rate(demo_app_requests_total[1m])                                            # request rate
histogram_quantile(0.95, rate(demo_app_request_latency_seconds_bucket[5m]))  # p95 latency
demo_app_memory_usage_mb                                                     # memory
```

Grafana dashboards used: Kubernetes cluster monitoring (ID 6417) and
Node Exporter Full (ID 1860).

## Also covered
- **Service mesh:** sidecar proxies for traffic management, mTLS and per-request telemetry
- **Operators:** custom resources plus a controller loop that reconciles the desired state
