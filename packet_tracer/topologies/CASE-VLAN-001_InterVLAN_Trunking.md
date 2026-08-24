# Cisco Packet Tracer Lab: CASE-VLAN-001
## Inter-VLAN Routing Sub-Interface Administratively Down

### 1. Topology Diagram
```text
[ PC-10 (Fa0) ] ---- [ Switch S1 (Fa0/1) ]
                        [ Switch S1 (Gi0/1) ] ==== [ Router R1 (Gi0/0) ]
[ Server-30 (Fa0) ] - [ Switch S1 (Fa0/2) ]
```

### 2. Device Port Allocations & Addressing
- **Router R1**:
  - `GigabitEthernet0/0.10`: `192.168.10.1/24`, Encapsulation dot1Q 10
  - `GigabitEthernet0/0.30`: `192.168.30.1/24`, Encapsulation dot1Q 30 (`administratively down`)
- **Switch S1**:
  - `FastEthernet0/1`: Access VLAN 10 (Connected to PC-10: `192.168.10.10`)
  - `FastEthernet0/2`: Access VLAN 30 (Connected to Server-30: `192.168.30.50`)
  - `GigabitEthernet0/1`: 802.1Q Trunk link to R1 `Gi0/0`

### 3. Fault Injection Command
```ios
Router# configure terminal
Router(config)# interface GigabitEthernet0/0.30
Router(config-subif)# shutdown
Router(config-subif)# end
```

### 4. Raw CLI Symptom Evidence
```text
PC> ping 192.168.30.50
Pinging 192.168.30.50 with 32 bytes of data:
Request timed out.
Request timed out.
Request timed out.
Request timed out.
Ping statistics for 192.168.30.50:
    Packets: Sent = 4, Received = 0, Lost = 4 (100% loss)

=== R1: show ip interface brief ===
Interface              IP-Address      OK? Method Status                Protocol
GigabitEthernet0/0      unassigned      YES unset  up                    up
GigabitEthernet0/0.10   192.168.10.1    YES manual up                    up
GigabitEthernet0/0.30   192.168.30.1    YES manual administratively down down
```

### 5. Verified Remediation Command
```ios
Router(config)# interface GigabitEthernet0/0.30
Router(config-subif)# no shutdown
Router(config-subif)# end
```

### 6. Post-Remediation Verification Output
```text
PC> ping 192.168.30.50
Pinging 192.168.30.50 with 32 bytes of data:
Reply from 192.168.30.50: bytes=32 time<1ms TTL=127
Reply from 192.168.30.50: bytes=32 time<1ms TTL=127
Reply from 192.168.30.50: bytes=32 time<1ms TTL=127
Reply from 192.168.30.50: bytes=32 time<1ms TTL=127

Ping statistics for 192.168.30.50:
    Packets: Sent = 4, Received = 4, Lost = 0 (0% loss)
```
