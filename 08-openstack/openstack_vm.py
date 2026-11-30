"""
Create a network, a subnet and a VM on OpenStack using only the REST APIs
(no SDK): Keystone for authentication, Neutron for networking, Nova for compute.

Example:
    export OS_PASSWORD='...'            # or you will be prompted
    python openstack_vm.py --host 10.0.0.10 --username demo --project demo \
        --network_name net1 --subnet_name subnet1 --subnet_ip 192.168.50.0/24 \
        --vm_name vm1 --image_id <IMAGE_UUID> --flavor_id <FLAVOR_ID>
"""

import argparse
import getpass
import os
import sys

import requests


# Authentication (Keystone): password auth scoped to a project
def authentication(auth_url, username, password, project):
    auth_data = {
        "auth": {
            "identity": {
                "methods": ["password"],
                "password": {
                    "user": {
                        "name": username,
                        "domain": {"name": "Default"},
                        "password": password,
                    }
                },
            },
            "scope": {"project": {"name": project, "domain": {"name": "Default"}}},
        }
    }

    response = requests.post(auth_url, json=auth_data, timeout=30)
    if response.status_code != 201:          # 201 Created: token issued
        sys.exit(f"Authentication failed: {response.text}")

    print("Token received")
    return response.headers["X-Subject-Token"]   # token is returned in a header


# Create network (Neutron)
def create_network(neutron_url, headers, network_name):
    body = {"network": {"name": network_name, "admin_state_up": True}}
    response = requests.post(f"{neutron_url}/networks", headers=headers, json=body, timeout=30)
    if response.status_code != 201:
        sys.exit(f"Network creation failed: {response.text}")

    network_id = response.json()["network"]["id"]
    print("Network created:", network_id)
    return network_id


# Create subnet inside the network (Neutron)
def create_subnet(neutron_url, headers, network_id, subnet_name, cidr):
    body = {"subnet": {"network_id": network_id, "ip_version": 4,
                       "cidr": cidr, "name": subnet_name}}
    response = requests.post(f"{neutron_url}/subnets", headers=headers, json=body, timeout=30)
    if response.status_code != 201:
        sys.exit(f"Subnet creation failed: {response.text}")
    print("Subnet created:", response.json()["subnet"]["id"])


# Create VM attached to the network (Nova)
def create_vm(nova_url, headers, network_id, vm_name, image_id, flavor_id):
    body = {"server": {"name": vm_name, "imageRef": image_id,
                       "flavorRef": flavor_id, "networks": [{"uuid": network_id}]}}
    response = requests.post(f"{nova_url}/servers", headers=headers, json=body, timeout=30)
    if response.status_code not in (200, 202):   # 202 Accepted: build in progress
        sys.exit(f"VM creation failed: {response.text}")
    print("VM creation started:", response.json()["server"]["id"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="OpenStack automation via REST APIs")
    parser.add_argument("--host", required=True, help="OpenStack controller IP / hostname")
    parser.add_argument("--scheme", default="http", choices=["http", "https"])
    parser.add_argument("--username", required=True)
    parser.add_argument("--project", required=True)
    parser.add_argument("--network_name", required=True)
    parser.add_argument("--subnet_name", required=True)
    parser.add_argument("--subnet_ip", required=True, help="subnet CIDR, e.g. 192.168.50.0/24")
    parser.add_argument("--vm_name", required=True)
    parser.add_argument("--image_id", required=True, help="Glance image UUID")
    parser.add_argument("--flavor_id", required=True, help="Nova flavor ID")
    args = parser.parse_args()

    # Never hardcode passwords: read from the environment or prompt
    password = os.environ.get("OS_PASSWORD") or getpass.getpass("OpenStack password: ")

    base = f"{args.scheme}://{args.host}"
    auth_url = f"{base}:5000/v3/auth/tokens"
    nova_url = f"{base}:8774/v2.1"
    neutron_url = f"{base}:9696/v2.0"

    token = authentication(auth_url, args.username, password, args.project)
    headers = {"X-Auth-Token": token, "Content-Type": "application/json"}

    network_id = create_network(neutron_url, headers, args.network_name)
    create_subnet(neutron_url, headers, network_id, args.subnet_name, args.subnet_ip)
    create_vm(nova_url, headers, network_id, args.vm_name, args.image_id, args.flavor_id)
