# Cisco Packet Tracer Lab: CASE-ACL-001
## Standard ACL Inadvertently Blocking Legitimate Host Traffic

### 1. Topology Diagram
```text
[ Management PC (192.168.10.25) ] ---- [ Router R1 (Gi0/0) ] ==== (Gi0/1) [ Server Farm (10.0.0.50) ]
```

### 2. Device Port Allocations & Addressing
- **Management PC**: IP `192.168.10.25/24`, Gateway `192.168.10.1`
- **Router R1**:
  - `GigabitEthernet0/0`: `192.168.10.1/24`
  - `GigabitEthernet0/1`: `10.0.0.1/24` (Outbound ACL 10 applied)
- **Server Farm**: IP `10.0.0.50/24`

### 3. Fault Condition
ACL 10 contains an explicit deny for host `192.168.10.25` that prevents the management workstation from reaching the server farm.

### 4. Raw CLI Symptom Evidence
```text
=== PC: ping 10.0.0.50 ===
Pinging 10.0.0.50 with 32 bytes of data:
Reply from 192.168.10.1: Destination host unreachable.
Reply from 192.168.10.1: Destination host unreachable.

=== R1: show access-lists ===
Standard IP access list 10
    10 deny 192.168.10.25 (32 matches)
    20 permit 192.168.10.0, wildcard bits 0.0.0.255 (156 matches)
```

### 5. Verified Remediation Command
```ios
R1# configure terminal
R1(config)# ip access-list standard 10
R1(config-std-nacl)# no 10
R1(config-std-nacl)# end
```

### 6. Post-Remediation Verification Output
```text
PC> ping 10.0.0.50
Pinging 10.0.0.50 with 32 bytes of data:
Reply from 10.0.0.50: bytes=32 time<1ms TTL=127
Reply from 10.0.0.50: bytes=32 time<1ms TTL=127
Reply from 10.0.0.50: bytes=32 time<1ms TTL=127

Ping statistics for 10.0.0.50:
    Packets: Sent = 4, Received = 4, Lost = 0 (0% loss)
```
