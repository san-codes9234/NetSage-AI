# Cisco Packet Tracer Lab: CASE-GW-001
## Host Default Gateway Configured Outside Local Subnet

### 1. Topology Diagram
```text
[ Engineering PC (192.168.1.50) ] ---- [ Switch S1 ] ---- (Gi0/0 - 192.168.1.1) [ Router R1 ]
```

### 2. Device Port Allocations & Addressing
- **Router R1**: `GigabitEthernet0/0`: `192.168.1.1/24`
- **Host PC**: Configured IP `192.168.1.50/24`, Default Gateway `192.168.2.1` (Outside local `/24` subnet)

### 3. Fault Condition
The workstation attempts to ARP for `192.168.2.1` on its local subnet `192.168.1.0/24`, but no device responds because the gateway address belongs to a different subnet.

### 4. Raw CLI Symptom Evidence
```text
=== PC: ipconfig /all ===
FastEthernet0 Connection:
   IPv4 Address. . . . . . . . . . . : 192.168.1.50
   Subnet Mask . . . . . . . . . . . : 255.255.255.0
   Default Gateway . . . . . . . . . : 192.168.2.1

=== PC: ping 8.8.8.8 ===
Pinging 8.8.8.8 with 32 bytes of data:
Request timed out.
Request timed out.
```

### 5. Verified Remediation Command
```text
PC> ipconfig /all
Set Default Gateway to 192.168.1.1
```

### 6. Post-Remediation Verification Output
```text
=== PC: ping 192.168.1.1 ===
Pinging 192.168.1.1 with 32 bytes of data:
Reply from 192.168.1.1: bytes=32 time<1ms TTL=255
Reply from 192.168.1.1: bytes=32 time<1ms TTL=255

=== PC: ping 8.8.8.8 ===
Pinging 8.8.8.8 with 32 bytes of data:
Reply from 8.8.8.8: bytes=32 time=10ms TTL=56
```
