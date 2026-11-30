# 08 · OpenStack via REST APIs

`openstack_vm.py` provisions infrastructure with **plain HTTP calls**, no SDK and
no CLI, to show what the OpenStack services actually do:

| Step | Service | Call |
|---|---|---|
| 1 | **Keystone** (identity) | `POST /v3/auth/tokens` returns a token in the `X-Subject-Token` header |
| 2 | **Neutron** (network) | `POST /v2.0/networks` |
| 3 | **Neutron** | `POST /v2.0/subnets` |
| 4 | **Nova** (compute) | `POST /v2.1/servers` returns `202 Accepted`, the build continues asynchronously |

```bash
pip install requests
export OS_PASSWORD='...'     # never hardcode credentials
python openstack_vm.py --host <controller-ip> --username <user> --project <project> \
  --network_name net1 --subnet_name subnet1 --subnet_ip 192.168.50.0/24 \
  --vm_name vm1 --image_id <glance-image-uuid> --flavor_id <flavor-id>
```

In the lab, OpenStack was installed on a Fedora VM and used with two projects.
The same steps were also done through the CLI (`openstack network create`,
`openstack server create`, and so on).
