"""
NETCONF network automation with ncclient.

For each device (a RAN node, a router and a core node running as NETCONF
containers) the script:
  1. opens a NETCONF session over SSH
  2. edit-config: sets IPv4 address/prefix on each interface (candidate datastore)
  3. get-config: prints the candidate configuration
  4. validates that every expected interface/IP/prefix is present
  5. commits candidate -> running only if validation succeeds
  6. prints the running and startup datastores

The lab environment (docker-compose with NETCONF devices + YANG models) is
the course repository: https://github.com/unusualfor/network-automation
Equivalent netconf-console2 commands are shown in the comments.

Credentials default to the lab containers' defaults and can be overridden
with NETCONF_USER / NETCONF_PASSWORD.
"""

import os

from lxml import etree
from ncclient import manager

USER = os.environ.get("NETCONF_USER", "admin")
PASSWORD = os.environ.get("NETCONF_PASSWORD", "admin")

# XML payload for one interface IPv4 address (ietf-interfaces + ietf-ip)
EDIT_CONFIG_TEMPLATE = '''
<config xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
    <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
        <interface>
            <name>{iface}</name>
            <ipv4 xmlns="urn:ietf:params:xml:ns:yang:ietf-ip">
                <address>
                    <ip>{ip}</ip>
                    <prefix-length>{netmask}</prefix-length>
                </address>
            </ipv4>
        </interface>
    </interfaces>
</config>
'''

# Target topology: RAN (830) --10.0.1.0/30-- Router (831) --10.0.2.0/30-- Core (832)
devices = [
    {
        "name": "ran", "host": "127.0.0.1", "port": 830,
        "interfaces": [
            {"name": "eth0", "ip": "192.168.1.51", "prefix-length": "24"},
            {"name": "backhaul0", "ip": "10.0.1.1", "prefix-length": "30"},
        ],
    },
    {
        "name": "router", "host": "127.0.0.1", "port": 831,
        "interfaces": [
            {"name": "eth0", "ip": "192.168.1.21", "prefix-length": "24"},
            {"name": "eth1", "ip": "10.0.1.2", "prefix-length": "30"},
            {"name": "eth2", "ip": "10.0.2.1", "prefix-length": "30"},
        ],
    },
    {
        "name": "core", "host": "127.0.0.1", "port": 832,
        "interfaces": [
            {"name": "eth0", "ip": "192.168.1.31", "prefix-length": "24"},
            {"name": "eth1", "ip": "10.0.2.2", "prefix-length": "30"},
        ],
    },
]


def connect_device(device):
    """Open a NETCONF session over SSH.
    netconf-console2 --host HOST --port PORT --user USER --password PASS"""
    try:
        m = manager.connect(
            host=device["host"],
            port=device.get("port", 830),
            username=USER,
            password=PASSWORD,
            hostkey_verify=False,   # lab containers: no SSH host key checking
            allow_agent=False,
            look_for_keys=False,
            timeout=10,
        )
        print(f"Connected to {device['name']} ({device['host']}:{device['port']})")
        return m
    except Exception as e:
        print(f"Failed to connect to {device['name']}: {e}")
        return None


def edit_config(m, interfaces):
    """Set IPv4 address/prefix on each interface in the candidate datastore.
    netconf-console2 ... --db candidate --edit-config payload.xml"""
    for iface in interfaces:
        config_xml = EDIT_CONFIG_TEMPLATE.format(
            iface=iface["name"], ip=iface["ip"], netmask=iface["prefix-length"])
        try:
            m.edit_config(target='candidate', config=config_xml)
            print(f"Configured {iface['name']} -> {iface['ip']}/{iface['prefix-length']}")
        except Exception as e:
            print(f"edit-config failed for {iface['name']}: {e}")


def print_datastore(m, source):
    """netconf-console2 ... --db SOURCE --get-config"""
    try:
        response = m.get_config(source=source)
        print(f"{source} datastore:")
        print(etree.tostring(response.data_ele, pretty_print=True).decode())
    except Exception as e:
        print(f"get-config ({source}) failed: {e}")


def validate_candidate_config(m, interfaces):
    """Check that the candidate contains the expected names, IPs and prefixes."""
    try:
        xml_str = etree.tostring(m.get_config(source='candidate').data_ele).decode()
        for iface in interfaces:
            if iface["name"] not in xml_str:
                print(f"Validation failed: interface {iface['name']} not found")
                return False
            if iface["ip"] not in xml_str:
                print(f"Validation failed: IP {iface['ip']} not found for {iface['name']}")
                return False
            if f"<prefix-length>{iface['prefix-length']}</prefix-length>" not in xml_str:
                print(f"Validation failed: prefix-length {iface['prefix-length']} not found for {iface['name']}")
                return False
        print("Validation successful: configuration looks correct")
        return True
    except Exception as e:
        print(f"Validation error: {e}")
        return False


def commit_config(m):
    try:
        m.commit()
        print("Configuration committed to running datastore")
    except Exception as e:
        print(f"Commit failed: {e}")


def main():
    for device in devices:
        m = connect_device(device)
        if not m:
            continue
        edit_config(m, device["interfaces"])
        print_datastore(m, "candidate")
        if validate_candidate_config(m, device["interfaces"]):
            commit_config(m)
        else:
            print("Skipping commit due to validation failure")
            m.discard_changes()
        print_datastore(m, "running")
        print_datastore(m, "startup")
        m.close_session()


if __name__ == "__main__":
    main()
