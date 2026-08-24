# Cisco Packet Tracer Lab: CASE-NAT-001
## NAT/PAT Pool Exhaustion Due to Missing Overload Keyword

### 1. Topology Diagram
```text
[ LAN PC-1 (192.168.1.10) ] ---- [ Router R1 (Gi0/0 - Inside) ] ==== (Gi0/1 - Outside) [ ISP Cloud (209.165.200.225) ]
[ LAN PC-2 (192.168.1.11) ] --/
```

### 2. Device Port Allocations & Addressing
- **Router R1**:
  - `GigabitEthernet0/0`: `192.168.1.1/24` (`ip nat inside`)
  - `GigabitEthernet0/1`: `209.165.200.225/30` (`ip nat outside`)
  - NAT Config: `ip nat inside source list 1 interface GigabitEthernet0/1` (Missing `overload`)

### 3. Fault Condition
Without the `overload` keyword, dynamic NAT allocates the single public IPv4 address to the first active host (PC-1). Subsequent connections from PC-2 fail because the 1-to-1 NAT translation table is exhausted.

### 4. Raw CLI Symptom Evidence
```text
=== PC-2: ping 8.8.8.8 ===
Pinging 8.8.8.8 with 32 bytes of data:
Request timed out.
Request timed out.

=== R1: show ip nat statistics ===
Total active translations: 1 (0 static, 1 dynamic, 0 extended)
Outside interfaces: GigabitEthernet0/1
Inside interfaces: GigabitEthernet0/0
Hits: 12  Misses: 45
Expired translations: 0
Dynamic mappings:
-- Inside Source
 access-list 1 interface GigabitEthernet0/1 refcount 1
```

### 5. Verified Remediation Command
```ios
R1# configure terminal
R1(config)# no ip nat inside source list 1 interface GigabitEthernet0/1
R1(config)# ip nat inside source list 1 interface GigabitEthernet0/1 overload
R1(config)# end
```

### 6. Post-Remediation Verification Output
```text
=== PC-2: ping 8.8.8.8 ===
Pinging 8.8.8.8 with 32 bytes of data:
Reply from 8.8.8.8: bytes=32 time=12ms TTL=54
Reply from 8.8.8.8: bytes=32 time=11ms TTL=54

=== R1: show ip nat translations ===
Pro Inside global          Inside local           Outside local          Outside global
icmp 209.165.200.225:1     192.168.1.10:1         8.8.8.8:1              8.8.8.8:1
icmp 209.165.200.225:2     192.168.1.11:1         8.8.8.8:1              8.8.8.8:1
```
