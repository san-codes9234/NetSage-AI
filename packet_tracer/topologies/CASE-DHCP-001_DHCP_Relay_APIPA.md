# Cisco Packet Tracer Lab: CASE-DHCP-001
## Missing DHCP Helper Address on Inter-VLAN Sub-Interface

### 1. Topology Diagram
```text
[ Client PC-20 ] ---- [ Switch S1 ] ==== (Gi0/0) [ Router R1 ] ---- [ DHCP Server (192.168.10.50) ]
```

### 2. Device Port Allocations & Addressing
- **DHCP Server**: IP `192.168.10.50/24`, Default Gateway `192.168.10.1`, Scope: `192.168.20.100 - 192.168.20.200`
- **Router R1**:
  - `GigabitEthernet0/0.10`: `192.168.10.1/24` (Server VLAN)
  - `GigabitEthernet0/0.20`: `192.168.20.1/24` (Client VLAN — missing `ip helper-address`)

### 3. Fault Condition
Client PC-20 sends DHCP Discover broadcasts, but Router R1 drops the broadcast because no DHCP relay helper address is configured on `Gi0/0.20`. Client self-assigns an APIPA address (`169.254.x.x`).

### 4. Raw CLI Symptom Evidence
```text
=== PC-20: ipconfig /all ===
FastEthernet0 Connection:
   Connection-specific DNS Suffix: 
   Physical Address. . . . . . . . . : 0001.42D5.B2A1
   Link-local IPv6 Address . . . . . : FE80::201:42FF:FED5:B2A1
   IPv4 Address. . . . . . . . . . . : 169.254.120.45
   Subnet Mask . . . . . . . . . . . : 255.255.0.0
   Default Gateway . . . . . . . . . : 0.0.0.0
   DHCP Server . . . . . . . . . . . : 0.0.0.0

=== R1: show running-config interface GigabitEthernet0/0.20 ===
interface GigabitEthernet0/0.20
 encapsulation dot1Q 20
 ip address 192.168.20.1 255.255.255.0
```

### 5. Verified Remediation Command
```ios
R1# configure terminal
R1(config)# interface GigabitEthernet0/0.20
R1(config-subif)# ip helper-address 192.168.10.50
R1(config-subif)# end
```

### 6. Post-Remediation Verification Output
```text
PC-20> ipconfig /renew
FastEthernet0 Connection:
   Connection-specific DNS Suffix: corp.local
   IPv4 Address. . . . . . . . . . . : 192.168.20.101
   Subnet Mask . . . . . . . . . . . : 255.255.255.0
   Default Gateway . . . . . . . . . : 192.168.20.1
   DHCP Server . . . . . . . . . . . : 192.168.10.50

PC-20> ping 192.168.10.50
Pinging 192.168.10.50 with 32 bytes of data:
Reply from 192.168.10.50: bytes=32 time<1ms TTL=127
Reply from 192.168.10.50: bytes=32 time<1ms TTL=127
```
