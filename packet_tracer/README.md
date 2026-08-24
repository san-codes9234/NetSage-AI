# Cisco Packet Tracer Lab Blueprints & Case Replication

This directory documents the topologies, device configurations, and replication instructions for the 31 troubleshooting cases in NetSage AI.

---

## Topology Overview

### 1. Inter-VLAN & Subnet Routing Lab (`CASE-VLAN-001` through `CASE-VLAN-005`)
- **Devices**:
  - Router `R1` (Cisco 2911 or 4321)
  - Switch `S1` (Cisco Catalyst 2960)
  - Switch `S2` (Cisco Catalyst 2960)
  - Endpoints: `PC-A` (VLAN 10), `PC-B` (VLAN 20), `Server-B` (VLAN 30)
- **Subnets**:
  - VLAN 10 (Engineering): `192.168.10.0/24` (GW: `192.168.10.1`)
  - VLAN 20 (Sales): `192.168.20.0/24` (GW: `192.168.20.1`)
  - VLAN 30 (Servers): `192.168.30.0/24` (GW: `192.168.30.1`)
  - Trunk Link: `R1 Gig0/0` <-> `S1 Gig0/1` (802.1Q encapsulation)

### 2. Multi-Area Dynamic Routing Lab (`CASE-ROUT-001` through `CASE-ROUT-006`)
- **Devices**:
  - Router `R1` (HQ Gateway)
  - Router `R2` (Core Transit)
  - Router `R3` (Branch Gateway)
- **Protocols Tested**:
  - OSPFv2 (Area 0, Area 1, Passive Interfaces, MTU negotiation)
  - RIPv2 (Auto-summary, discontiguous networks)
  - Static Routes (Longest prefix match, floating routes)

### 3. Enterprise Edge Services & Security (`CASE-DHCP-*`, `CASE-DNS-*`, `CASE-ACL-*`, `CASE-NAT-*`, `CASE-WIFI-*`)
- **Services**:
  - DHCP Server (Relay / `ip helper-address`, scope exhaustion)
  - DNS Server (`A-records`, domain forwarding, service state)
  - Access Control Lists (Extended ACL 100/101, Wildcard masks, In/Out directions)
  - NAT / PAT (`ip nat inside source list ... overload`, inside/outside interfaces)
  - Wireless LAN (WPA2-PSK, SSID broadcast, AP uplink VLANs)

---

## Standard Diagnostic Commands for Evidence Collection

To extract evidence from any Packet Tracer lab into NetSage AI:

1. **Interface State**:
   ```cisco
   show ip interface brief
   show interfaces status
   ```
2. **Layer 2 / VLANs**:
   ```cisco
   show vlan brief
   show interfaces trunk
   show interfaces switchport
   ```
3. **Layer 3 / Routing**:
   ```cisco
   show ip route
   show ip protocols
   show ip ospf neighbor
   show ip ospf interface
   ```
4. **Services & Security**:
   ```cisco
   show access-lists
   show ip nat translations
   show ip dhcp binding
   show ip dhcp pool
   ```
