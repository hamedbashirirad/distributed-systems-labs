# 07 · Network automation with NETCONF/YANG

`netconf_config.py` configures a small mobile-network topology
(**RAN → router → core**, each a NETCONF device in a container) with
**ncclient**:

1. `edit-config` on the **candidate** datastore (IETF `ietf-interfaces` / `ietf-ip` YANG models)
2. `get-config` to print the candidate
3. validation of every interface, IP and prefix
4. `commit` to **running** only if validation passes, otherwise `discard-changes`

```
RAN     eth0 192.168.1.51/24   backhaul0 10.0.1.1/30 ──┐
Router  eth0 192.168.1.21/24   eth1 10.0.1.2/30 ───────┘   eth2 10.0.2.1/30 ──┐
Core    eth0 192.168.1.31/24   eth1 10.0.2.2/30 ──────────────────────────────┘
```

**Lab environment:** the NETCONF devices, YANG models and docker-compose file come
from the course repository
[unusualfor/network-automation](https://github.com/unusualfor/network-automation),
so they are not copied here.

```bash
git clone https://github.com/unusualfor/network-automation && cd network-automation
docker compose up -d
pip install ncclient lxml
python /path/to/netconf_config.py
```

Why the candidate datastore? Changes are staged, checked, and committed
atomically, so a half-applied configuration never reaches the running device.
