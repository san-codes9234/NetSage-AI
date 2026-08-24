# Topology - CASE-VLAN-001

PC-A (192.168.10.10/24 GW:192.168.10.1)
  |
[S1 Fa0/1 access VLAN 10]
  |
[S1] -- [S1 Fa0/2 access VLAN 30] -- Server-B (192.168.30.50/24 GW:192.168.30.1)
  |
[S1 Gi0/1 trunk 802.1Q VLAN10,30]
  |
[R1 Gi0/0 physical]
  |-- Gi0/0.10 192.168.10.1/24 encap dot1Q 10 UP
  |-- Gi0/0.30 192.168.30.1/24 encap dot1Q 30 ADMIN-DOWN <- FAULT

VLAN 10: 192.168.10.0/24 GW 192.168.10.1 (R1 Gi0/0.10)
VLAN 30: 192.168.30.0/24 GW 192.168.30.1 (R1 Gi0/0.30)

Devices: PC-PT, Server-PT, 2960-24TT switch, 2911 router
Cables: straight-through PC-A->S1 Fa0/1, Server-B->S1 Fa0/2, S1 Gi0/1->R1 Gi0/0
