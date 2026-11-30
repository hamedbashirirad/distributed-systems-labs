# 09 · Kubernetes

Deploy the REST API (lab 03) on a **k0s** cluster with preconfigured tasks
injected from a **ConfigMap**.

| File | Resource | Purpose |
|---|---|---|
| `configmap.yaml` | ConfigMap | two preconfigured tasks as `my_res.json` |
| `deployment.yaml` | Deployment | 3 replicas, ConfigMap mounted at `/etc/my_res.json` with `subPath` |
| `service-clusterip.yaml` | Service | stable in-cluster DNS name `rest-api:5001` |
| `service-nodeport.yaml` | Service | access from outside the cluster |
| `nettools-pod.yaml` | Pod | debug shell with curl/dig/tcpdump |

```bash
# 1. build and push the image (see lab 05), then set it in deployment.yaml
docker build -f 05-docker/Dockerfile -t <user>/rest-api:v1 03-rest-api
docker push <user>/rest-api:v1

# 2. deploy (prefix with "sudo k0s" on k0s)
kubectl apply -f 09-kubernetes/configmap.yaml
kubectl apply -f 09-kubernetes/deployment.yaml
kubectl apply -f 09-kubernetes/service-clusterip.yaml
kubectl get pods -o wide

# 3. test from inside the cluster
kubectl apply -f 09-kubernetes/nettools-pod.yaml
kubectl exec -it nettools -- curl http://rest-api:5001/time/v1/tasks
```

**Design note: state and replicas.** Each replica keeps tasks **in memory**, so a
task created with `POST` exists only in the pod that handled it. A later `GET`
through the Service may reach a different pod and return `404`. The ConfigMap
tasks work everywhere because every pod loads them at start-up. A production
version would move state to a shared store (e.g. Redis or a database) so the pods
become truly stateless.
