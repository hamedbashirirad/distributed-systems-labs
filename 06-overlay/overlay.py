"""
Overlay networks between Linux network namespaces: GRE, VXLAN and WireGuard.

Topology (all namespaces on one Linux host):

    H1 --- R1 ====== Rmid ====== R2 --- H2
  .10.1   (br0)  .1.0/24  .2.0/24  (br0)   .10.2

H1 and H2 share the subnet 192.168.10.0/24 but sit behind different routers.
A Layer-2 tunnel between R1 and R2 is bridged with the host-facing
interfaces, so H1 and H2 can reach each other as if on the same LAN.

Modes:
    gre    GRE TAP (Ethernet over GRE)
    vxlan  VXLAN, VNI 100, UDP 4789
    wg     GRE TAP running inside an encrypted WireGuard tunnel

Usage (root required):
    sudo python3 overlay.py -p H1 -t H2 -m vxlan

WireGuard keys are generated at run time in the current directory and are
git-ignored. Never commit *.key files.
"""

import argparse
import subprocess

# Execute a shell command and display its output 
def run(cmd):
    print(f"[CMD] {cmd}")
    subprocess.run(cmd, shell=True)

# Remove previous namespaces, links, and key files to ensure a clean start
def cleanup():
    print("\nCleaning old namespaces and links...\n")

    # Delete existing network namespaces
    for ns in ["R1", "Rmid", "R2", "H1", "H2"]:
        run(f"sudo ip netns delete {ns}")

    # Delete leftover virtual interfaces in the root namespace
    for link in ["r1", "mid1", "r2", "mid2", "h1", "r1h", "h2", "r2h"]:
        run(f"sudo ip link delete {link}")

    # Remove WireGuard key files
    for f in ["r1_private.key", "r2_private.key", "r1_public.key", "r2_public.key"]:
        run(f"rm -f {f}")

# Create base topology (routers, hosts, links, IP configuration, and routing)
def initial_setup():
    for namespace in ["R1", "R2", "Rmid", "H1", "H2"]:  
        run(f"sudo ip netns add {namespace}")

    run("ip netns list")

    # Create veth pairs to connect routers and hosts
    run("sudo ip link add r1 type veth peer name mid1")  
    run("sudo ip link add r2 type veth peer name mid2")
    run("sudo ip link add h1 type veth peer name r1h")
    run("sudo ip link add h2 type veth peer name r2h")

    # Move interfaces to their corresponding namespaces
    run("sudo ip link set r1 netns R1") 
    run("sudo ip link set r2 netns R2")
    run("sudo ip link set mid1 netns Rmid")
    run("sudo ip link set mid2 netns Rmid")
    run("sudo ip link set h1 netns H1")
    run("sudo ip link set r1h netns R1")
    run("sudo ip link set h2 netns H2")
    run("sudo ip link set r2h netns R2")

    # Assign IP addresses to interfaces
    run("sudo ip netns exec R1 ip addr add 192.168.1.1/24 dev r1") 
    run("sudo ip netns exec Rmid ip addr add 192.168.1.2/24 dev mid1")
    run("sudo ip netns exec Rmid ip addr add 192.168.2.2/24 dev mid2")
    run("sudo ip netns exec R2 ip addr add 192.168.2.1/24 dev r2")
    run("sudo ip netns exec H1 ip addr add 192.168.10.1/24 dev h1")
    run("sudo ip netns exec H2 ip addr add 192.168.10.2/24 dev h2")

    # Create bridges in R1 and R2 (used to connect tunnel interface with host interface)
    run("sudo ip netns exec R1 ip link add br0 type bridge") 
    run("sudo ip netns exec R2 ip link add br0 type bridge")

    # Enable all interfaces
    run("sudo ip netns exec R1 ip link set r1 up") 
    run("sudo ip netns exec R1 ip link set r1h up")
    run("sudo ip netns exec R2 ip link set r2 up")
    run("sudo ip netns exec R2 ip link set r2h up")
    run("sudo ip netns exec Rmid ip link set mid1 up")
    run("sudo ip netns exec Rmid ip link set mid2 up")
    run("sudo ip netns exec H1 ip link set h1 up")
    run("sudo ip netns exec H2 ip link set h2 up")
    run("sudo ip netns exec R1 ip link set br0 up")
    run("sudo ip netns exec R2 ip link set br0 up")

    # Connect host-facing interfaces to bridge
    run("sudo ip netns exec R1 ip link set r1h master br0")
    run("sudo ip netns exec R2 ip link set r2h master br0")

    # Enable IP forwarding in intermediate router
    run("sudo ip netns exec Rmid sysctl -w net.ipv4.ip_forward=1") 

    # Add static routes between R1 and R2 through Rmid
    run("sudo ip netns exec R1 ip route add 192.168.2.0/24 via 192.168.1.2") 
    run("sudo ip netns exec R2 ip route add 192.168.1.0/24 via 192.168.2.2")

# Create VXLAN tunnel and attach it to bridge
def vxlan():
    run("sudo ip netns exec R1 ip link add vx1 type vxlan id 100 local 192.168.1.1 remote 192.168.2.1 nolearning dstport 4789")
    run("sudo ip netns exec R2 ip link add vx1 type vxlan id 100 local 192.168.2.1 remote 192.168.1.1 nolearning dstport 4789")

    run("sudo ip netns exec R1 ip link set vx1 up")
    run("sudo ip netns exec R2 ip link set vx1 up")

    run("sudo ip netns exec R1 ip link set vx1 master br0")
    run("sudo ip netns exec R2 ip link set vx1 master br0")

# Create GRE TAP tunnel (Layer 2 GRE) and attach it to bridge
def gre():
    run("sudo ip netns exec R1 ip link add gre1 type gretap local 192.168.1.1 remote 192.168.2.1")
    run("sudo ip netns exec R2 ip link add gre1 type gretap local 192.168.2.1 remote 192.168.1.1")

    run("sudo ip netns exec R1 ip link set gre1 up")
    run("sudo ip netns exec R2 ip link set gre1 up")

    run("sudo ip netns exec R1 ip link set gre1 master br0")
    run("sudo ip netns exec R2 ip link set gre1 master br0")

# Create WireGuard tunnel and run GRE TAP over it (encrypted Layer 2)
def wireguard():
    run("sudo ip netns exec R1 ip link add wg0 type wireguard")
    run("sudo ip netns exec R2 ip link add wg0 type wireguard")

    # Generate private and public keys
    run("sudo ip netns exec R1 wg genkey | sudo tee r1_private.key")
    run("sudo ip netns exec R2 wg genkey | sudo tee r2_private.key")
    run("sudo cat r1_private.key | sudo wg pubkey | sudo tee r1_public.key")
    run("sudo cat r2_private.key | sudo wg pubkey | sudo tee r2_public.key")

    # Set private keys
    run("sudo ip netns exec R1 wg set wg0 private-key r1_private.key")
    run("sudo ip netns exec R2 wg set wg0 private-key r2_private.key")

    # Assign IPs
    run("sudo ip netns exec R1 ip addr add 192.168.3.1/24 dev wg0")
    run("sudo ip netns exec R2 ip addr add 192.168.3.2/24 dev wg0")

    # Bring interfaces up first
    run("sudo ip netns exec R1 ip link set wg0 up")
    run("sudo ip netns exec R2 ip link set wg0 up")

    # Now extract the auto-selected listening ports
    run("sudo ip netns exec R1 wg show wg0 listen-port | sudo tee r1_port.txt")
    run("sudo ip netns exec R2 wg show wg0 listen-port | sudo tee r2_port.txt")

    # Configure peers
    run("sudo ip netns exec R1 wg set wg0 peer $(cat r2_public.key) endpoint 192.168.2.1:$(cat r2_port.txt) allowed-ips 192.168.3.2/32")
    run("sudo ip netns exec R2 wg set wg0 peer $(cat r1_public.key) endpoint 192.168.1.1:$(cat r1_port.txt) allowed-ips 192.168.3.1/32")

    # GRE over WireGuard for L2 bridging
    run("sudo ip netns exec R1 ip link add gt_wg type gretap local 192.168.3.1 remote 192.168.3.2")
    run("sudo ip netns exec R2 ip link add gt_wg type gretap local 192.168.3.2 remote 192.168.3.1")

    run("sudo ip netns exec R1 ip link set gt_wg up")
    run("sudo ip netns exec R2 ip link set gt_wg up")

    run("sudo ip netns exec R1 ip link set gt_wg master br0")
    run("sudo ip netns exec R2 ip link set gt_wg master br0")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Tunnel Script")
    parser.add_argument("-p", metavar='source', required=True, choices=["H1","H2"], help="Source host (H1 or H2)")
    parser.add_argument("-t", metavar='destination', required=True, choices=["H1","H2"], help="Target host (H1 or H2)")
    parser.add_argument("-m", metavar='Mode',required=True, choices=["gre", "vxlan", "wg"], help="Tunnel mode (gre, vxlan, wg)")

    args = parser.parse_args()

    cleanup()
    initial_setup()

    if args.m == "vxlan":
        vxlan()
    elif args.m == "gre":
        gre()
    elif args.m == "wg":
        wireguard()

    print("\nTesting connectivity...\n")
    target_ip = "192.168.10.2" if args.t == "H2" else "192.168.10.1"
    run(f"sudo ip netns exec {args.p} ping -c 7 {target_ip}")