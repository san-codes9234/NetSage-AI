# Laboratory Guide: CASE-VLAN-001

## Concept: Router-on-a-Stick / Inter-VLAN Routing Failure
**Case Identifier**: `CASE-VLAN-001`  
**Difficulty**: Easy / Baseline Demo  
**Target OSI Layer**: Layer 3 (Network Layer)  
**Intended Ground-Truth Fault**: Sub-interface `GigabitEthernet0/0.30` on Router `R1` is administratively disabled (`shutdown`).

---

## 1. Device Inventory
| Device Role | Device Name | Packet Tracer Model | Primary Purpose |
| :--- | :--- | :--- | :--- |
| **Router** | `R1` | Cisco 2911 (or 4321 / 1941) | Inter-VLAN Default Gateway (Router-on-a-Stick) |
| **Switch** | `S1` | Cisco Catalyst 2960-24TT | Layer 2 Access & 802.1Q Trunking |
| **Host 1** | `PC-A` | Generic PC (`PC-PT`) | Client endpoint in VLAN 10 |
| **Host 2** | `Server-B` | Generic Server (`Server-PT`) | Server endpoint in VLAN 30 |

---

## 2. Physical Topology & Cabling
```text
               +-----------------------+
               |       Router R1       |
               |  (Cisco 2911 / 4321)  |
               +-----------------------+
                           |
                           | GigabitEthernet0/0 (802.1Q Trunk)
                           | [Copper Straight-Through]
                           |
                           | GigabitEthernet0/1 (802.1Q Trunk)
               +-----------------------+
               |       Switch S1       |
               | (Cisco Catalyst 2960) |
               +-----------------------+
                  /                 \
   FastEthernet0/1 /                   \ FastEthernet0/2
   [Copper Straight]                   [Copper Straight]
   Access VLAN 10 /                     \ Access VLAN 30
                 /                       \
       +------------------+     +--------------------+
       |       PC-A       |     |      Server-B      |
       |  (192.168.10.10) |     |  (192.168.30.50)   |
       +------------------+     +--------------------+
```

---

## 3. Addressing & VLAN Plan
| Device | Interface | 802.1Q VLAN | IPv4 Address | Subnet Mask | Default Gateway |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **R1** | `GigabitEthernet0/0` | Untagged | *Unassigned* | *N/A* | *N/A* |
| **R1** | `GigabitEthernet0/0.10`| VLAN 10 | `192.168.10.1` | `255.255.255.0` (/24) | *N/A (Local Gateway)* |
| **R1** | `GigabitEthernet0/0.30`| VLAN 30 | `192.168.30.1` | `255.255.255.0` (/24) | *N/A (Local Gateway)* |
| **S1** | `VLAN 1` (Management)| VLAN 1 | `192.168.1.2` | `255.255.255.0` (/24) | `192.168.1.1` (Optional) |
| **PC-A** | `FastEthernet0` | VLAN 10 | `192.168.10.10` | `255.255.255.0` (/24) | `192.168.10.1` |
| **Server-B**| `FastEthernet0` | VLAN 30 | `192.168.30.50` | `255.255.255.0` (/24) | `192.168.30.1` |

---

## 4. Baseline Configuration Steps (Pre-Fault)

### Step 4.1: Switch S1 Configuration
Open CLI on `S1` and execute:
```cisco
enable
configure terminal
hostname S1

! 1. Create VLANs
vlan 10
 name Engineering
vlan 30
 name Servers
exit

! 2. Configure Access Ports for Endpoints
interface FastEthernet0/1
 description Connection to PC-A (VLAN 10)
 switchport mode access
 switchport access vlan 10
 no shutdown
exit

interface FastEthernet0/2
 description Connection to Server-B (VLAN 30)
 switchport mode access
 switchport access vlan 30
 no shutdown
exit

! 3. Configure 802.1Q Trunk to Router R1
interface GigabitEthernet0/1
 description Trunk Link to Router R1
 switchport mode trunk
 no shutdown
exit

end
write memory
```

### Step 4.2: Router R1 Configuration
Open CLI on `R1` and execute:
```cisco
enable
configure terminal
hostname R1

! 1. Enable Physical Parent Interface (No IP assigned)
interface GigabitEthernet0/0
 no ip address
 no shutdown
exit

! 2. Configure Sub-Interface for VLAN 10
interface GigabitEthernet0/0.10
 description Default Gateway for VLAN 10 (Engineering)
 encapsulation dot1Q 10
 ip address 192.168.10.1 255.255.255.0
 no shutdown
exit

! 3. Configure Sub-Interface for VLAN 30
interface GigabitEthernet0/0.30
 description Default Gateway for VLAN 30 (Servers)
 encapsulation dot1Q 30
 ip address 192.168.30.1 255.255.255.0
 no shutdown
exit

end
write memory
```

### Step 4.3: Endpoint Static IP Configurations
- **PC-A**:
  - IP Address: `192.168.10.10`
  - Subnet Mask: `255.255.255.0`
  - Default Gateway: `192.168.10.1`
- **Server-B**:
  - IP Address: `192.168.30.50`
  - Subnet Mask: `255.255.255.0`
  - Default Gateway: `192.168.30.1`

---

## 5. Baseline Verification (Proving Clean State)

Before injecting any fault, execute the following tests in Packet Tracer:

1. **PC-A Gateway Ping**:
   ```text
   PC> ping 192.168.10.1
   ```
   *Expected Baseline Result*: 4/4 replies received (`Reply from 192.168.10.1: bytes=32 time<1ms TTL=255`).

2. **Server-B Gateway Ping**:
   ```text
   Server> ping 192.168.30.1
   ```
   *Expected Baseline Result*: 4/4 replies received (`Reply from 192.168.30.1: bytes=32 time<1ms TTL=255`).

3. **End-to-End Inter-VLAN Ping (PC-A to Server-B)**:
   ```text
   PC> ping 192.168.30.50
   ```
   *Expected Baseline Result*: 4/4 replies received (first packet may timeout during ARP, followed by 3–4 replies with `TTL=127`).

4. **Router Interface State**:
   ```cisco
   R1# show ip interface brief
   ```
   *Expected Baseline Result*: Both `GigabitEthernet0/0.10` and `GigabitEthernet0/0.30` show Status `up` and Protocol `up`.

---

## 6. Single Controlled Fault Injection

Execute the following **single command** on Router `R1`:

```cisco
R1# configure terminal
R1(config)# interface GigabitEthernet0/0.30
R1(config-subif)# shutdown
R1(config-subif)# end
```

### Technical Explanation of Fault:
- Disabling `GigabitEthernet0/0.30` removes the Layer 3 interface for VLAN 30 from the active routing state.
- Router `R1` will no longer route packets destined for `192.168.30.0/24` and drops incoming traffic from VLAN 10 aimed at VLAN 30.
- VLAN 10 (`GigabitEthernet0/0.10`) remains fully operational (`up/up`).

---

## 7. Observed Symptom After Fault Injection

- **Test 1: PC-A pings its own default gateway (`192.168.10.1`)**:
  - *Expected Observation*: **SUCCESS** (4/4 received).
- **Test 2: PC-A pings Server-B (`192.168.30.50`)**:
  - *Expected Observation*: **FAILURE** (`Request timed out.` or `Destination host unreachable.` — 0/4 received).
- **Test 3: Server-B pings its gateway (`192.168.30.1`)**:
  - *Expected Observation*: **FAILURE** (`Request timed out.` — 0/4 received).

---

## 8. Evidence Collection Procedure

Run the following diagnostic show commands and capture the verbatim CLI output:

### Command 1: `R1# show ip interface brief`
- **Purpose**: Verify operational and administrative status of all router interfaces.
- **Expected Evidence**: `GigabitEthernet0/0.30` shows `administratively down` in Status and `down` in Protocol.

### Command 2: `S1# show interfaces trunk`
- **Purpose**: Verify that the trunk link between `S1` and `R1` is active and passing 802.1Q tags.
- **Expected Evidence**: `Gig0/1` is in mode `on`, encapsulation `802.1q`, status `trunking`.

### Command 3: `S1# show vlan brief`
- **Purpose**: Confirm that VLAN 10 and VLAN 30 exist in the switch VLAN database and ports Fa0/1 and Fa0/2 are correctly mapped.
- **Expected Evidence**: VLAN 10 (Fa0/1) and VLAN 30 (Fa0/2) are `active`.

### Command 4: `R1# show ip route`
- **Purpose**: Inspect the routing table to verify if the connected network `192.168.30.0/24` is present.
- **Expected Evidence**: `192.168.10.0/24` is present as directly connected, but `192.168.30.0/24` is absent because `G0/0.30` is down.

---

## 9. Ground-Truth Evidence Record

```yaml
case_id: "CASE-VLAN-001"
title: "VLAN 30 Inter-VLAN Sub-Interface Administratively Down"
category: "VLAN"
concept: "Router-on-a-Stick Sub-Interface State"
severity: "HIGH"
expected_osi_layer: 3
symptom: "PC-A (192.168.10.10) in VLAN 10 can ping its default gateway (192.168.10.1), but cannot reach Server-B (192.168.30.50) in VLAN 30."
topology_notes: "Router R1 (Gig0/0.10, Gig0/0.30) connected to Switch S1 (Gig0/1 trunk). PC-A on S1 Fa0/1 (VLAN 10), Server-B on S1 Fa0/2 (VLAN 30)."
device_context:
  devices:
    - name: "R1"
      interfaces:
        - name: "Gig0/0.10"
          ip: "192.168.10.1"
          mask: "255.255.255.0"
        - name: "Gig0/0.30"
          ip: "192.168.30.1"
          mask: "255.255.255.0"
    - name: "PC-A"
      gateway: "192.168.10.1"
      interfaces:
        - name: "NIC"
          ip: "192.168.10.10"
          mask: "255.255.255.0"
    - name: "Server-B"
      gateway: "192.168.30.1"
      interfaces:
        - name: "NIC"
          ip: "192.168.30.50"
          mask: "255.255.255.0"
show_outputs: "WAITING FOR REAL PACKET TRACER CAPTURE"
expected_fault: "Sub-interface GigabitEthernet0/0.30 on Router R1 is administratively down, preventing inter-VLAN routing to VLAN 30."
expected_evidence: "R1# show ip interface brief shows GigabitEthernet0/0.30 is 'administratively down down'."
expected_next_command: "show ip interface brief GigabitEthernet0/0.30"
expected_fix: |
  interface GigabitEthernet0/0.30
   no shutdown
verification_method: "In Packet Tracer, execute 'ping 192.168.30.50' from PC-A. Verify 4/4 replies received."
```

---

## 10. Remediation & Verification

### Fix Commands:
```cisco
R1# configure terminal
R1(config)# interface GigabitEthernet0/0.30
R1(config-subif)# no shutdown
R1(config-subif)# end
```

### Verification Command:
```text
PC> ping 192.168.30.50
```
*Expected Recovery*: 4/4 replies received from `192.168.30.50`.
