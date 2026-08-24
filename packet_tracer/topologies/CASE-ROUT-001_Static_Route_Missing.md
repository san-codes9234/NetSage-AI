# Cisco Packet Tracer Lab: CASE-ROUT-001
## Missing Static Route to Remote Subnet on Branch Router

### 1. Topology Diagram
```text
[ PC-1 (10.1.1.10) ] --- [ Router R1 ] ======= [ Router R2 ] --- [ Server-2 (10.2.2.10) ]
                            (Gi0/0/0)              (Gi0/0/0)
                           192.168.12.1/30        192.168.12.2/30
```

### 2. Device Port Allocations & Addressing
- **Router R1**:
  - `GigabitEthernet0/0/1`: `10.1.1.1/24` (LAN)
  - `GigabitEthernet0/0/0`: `192.168.12.1/30` (WAN to R2)
- **Router R2**:
  - `GigabitEthernet0/0/0`: `192.168.12.2/30` (WAN to R1)
  - `GigabitEthernet0/0/1`: `10.2.2.1/24` (LAN)
  - Static Route: `ip route 10.1.1.0 255.255.255.0 192.168.12.1`

### 3. Fault Condition
Router R1 has no route to `10.2.2.0/24` and no Gateway of Last Resort.

### 4. Raw CLI Symptom Evidence
```text
=== PC-1: ping 10.2.2.10 ===
Pinging 10.2.2.10 with 32 bytes of data:
Reply from 10.1.1.1: Destination host unreachable.
Reply from 10.1.1.1: Destination host unreachable.

=== R1: show ip route ===
Codes: L - local, C - connected, S - static
Gateway of last resort is not set

      10.0.0.0/8 is variably subnetted, 2 subnets, 2 masks
C        10.1.1.0/24 is directly connected, GigabitEthernet0/0/1
L        10.1.1.1/32 is directly connected, GigabitEthernet0/0/1
      192.168.12.0/24 is variably subnetted, 2 subnets, 2 masks
C        192.168.12.0/30 is directly connected, GigabitEthernet0/0/0
L        192.168.12.1/32 is directly connected, GigabitEthernet0/0/0
```

### 5. Verified Remediation Command
```ios
R1# configure terminal
R1(config)# ip route 10.2.2.0 255.255.255.0 192.168.12.2
R1(config)# end
```

### 6. Post-Remediation Verification Output
```text
PC-1> ping 10.2.2.10
Pinging 10.2.2.10 with 32 bytes of data:
Reply from 10.2.2.10: bytes=32 time=4ms TTL=126
Reply from 10.2.2.10: bytes=32 time=2ms TTL=126
Reply from 10.2.2.10: bytes=32 time=2ms TTL=126
Reply from 10.2.2.10: bytes=32 time=2ms TTL=126

Ping statistics for 10.2.2.10:
    Packets: Sent = 4, Received = 4, Lost = 0 (0% loss)
```
