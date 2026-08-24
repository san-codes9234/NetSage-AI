# Packet Tracer Topology: CASE-VLAN-001

## File Name Convention
Save the Packet Tracer file in this directory as:
`packet_tracer/topologies/CASE-VLAN-001.pkt`

---

## Topology Summary
- **Type**: Router-on-a-Stick (802.1Q Inter-VLAN Routing)
- **Devices**:
  - `R1`: Cisco 2911 (or 4321 / 1941)
  - `S1`: Cisco Catalyst 2960-24TT
  - `PC-A`: Generic PC
  - `Server-B`: Generic Server
- **Cables**:
  - `R1 G0/0` to `S1 G0/1` (Copper Straight-Through)
  - `S1 Fa0/1` to `PC-A Fa0` (Copper Straight-Through)
  - `S1 Fa0/2` to `Server-B Fa0` (Copper Straight-Through)

---

## Configuration Script Copy-Paste

### Switch S1:
```cisco
enable
configure terminal
hostname S1
vlan 10
 name Engineering
vlan 30
 name Servers
exit
interface FastEthernet0/1
 switchport mode access
 switchport access vlan 10
 no shutdown
exit
interface FastEthernet0/2
 switchport mode access
 switchport access vlan 30
 no shutdown
exit
interface GigabitEthernet0/1
 switchport mode trunk
 no shutdown
exit
end
```

### Router R1:
```cisco
enable
configure terminal
hostname R1
interface GigabitEthernet0/0
 no ip address
 no shutdown
exit
interface GigabitEthernet0/0.10
 encapsulation dot1Q 10
 ip address 192.168.10.1 255.255.255.0
 no shutdown
exit
interface GigabitEthernet0/0.30
 encapsulation dot1Q 30
 ip address 192.168.30.1 255.255.255.0
 no shutdown
exit
end
```

---

## Fault Injection to Save as Broken State:
```cisco
R1(config)# interface GigabitEthernet0/0.30
R1(config-subif)# shutdown
```
Save the `.pkt` file in this broken state so it can be loaded directly for demonstration and verification.
