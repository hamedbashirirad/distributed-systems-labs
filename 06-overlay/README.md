# 06 · Overlay networks: GRE, VXLAN, WireGuard

`overlay.py` builds a small routed topology from **Linux network namespaces** and
connects two hosts on the **same subnet** across it with a Layer-2 tunnel.

```
    H1 ─── R1 ═════════ Rmid ═════════ R2 ─── H2
192.168.10.1   192.168.1.0/24   192.168.2.0/24   192.168.10.2
          (br0)                               (br0)
```

R1 and R2 route to each other via Rmid. The tunnel interface is attached to a
bridge (`br0`) together with the host-facing veth, so H1 and H2 behave as if on
one LAN.

| Mode | Tunnel | Notes |
|---|---|---|
| `gre` | `gretap` | Ethernet over GRE, no encryption |
| `vxlan` | VXLAN, VNI 100, UDP 4789 | the data-centre standard, 24-bit segment ID |
| `wg` | GRE TAP **inside** WireGuard | WireGuard is Layer 3 only, so GRE TAP on top carries Ethernet; keys generated at run time |

```bash
sudo python3 overlay.py -p H1 -t H2 -m vxlan    # builds topology and pings H2 from H1
sudo python3 overlay.py -p H1 -t H2 -m wg
```

Each run cleans up the namespaces from the previous one.

Useful checks:
```bash
sudo ip netns exec R1 tcpdump -ni r1          # see the encapsulated traffic
sudo ip netns exec R1 wg show                 # WireGuard peers and handshakes
```

> Generated `*.key` files are git-ignored. Never commit private keys.
