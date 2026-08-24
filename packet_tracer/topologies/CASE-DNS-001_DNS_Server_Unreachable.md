# Cisco Packet Tracer Lab: CASE-DNS-001
## Incorrect DNS Server IP Assigned in DHCP Scope

### 1. Topology Diagram
```text
[ Client PC ] ---- [ Switch S1 ] ---- (Gi0/0) [ Router R1 (DHCP Server) ]
                                          |
                                    [ DNS Server (192.168.1.10) ]
```

### 2. Device Port Allocations & Addressing
- **DNS Server**: IP `192.168.1.10/24`, Host record: `web.corp.local -> 192.168.1.50`
- **Router R1 DHCP Pool**: `dns-server 192.168.1.250` (Typo in DNS server IP)

### 3. Fault Condition
Client acquires IP `192.168.1.105` with DNS server `192.168.1.250`. Hostname resolution fails.

### 4. Raw CLI Symptom Evidence
```text
=== PC: nslookup web.corp.local ===
*** Can't find web.corp.local: No answer
DNS request timed out.
    timeout was 2 seconds.

=== PC: ipconfig /all ===
FastEthernet0 Connection:
   IPv4 Address. . . . . . . . . . . : 192.168.1.105
   Subnet Mask . . . . . . . . . . . : 255.255.255.0
   Default Gateway . . . . . . . . . : 192.168.1.1
   DNS Servers . . . . . . . . . . . : 192.168.1.250
```

### 5. Verified Remediation Command
```ios
R1# configure terminal
R1(config)# ip dhcp pool LAN_POOL
R1(dhcp-config)# dns-server 192.168.1.10
R1(dhcp-config)# end
```

### 6. Post-Remediation Verification Output
```text
=== PC: ipconfig /renew ===
   DNS Servers . . . . . . . . . . . : 192.168.1.10

=== PC: nslookup web.corp.local ===
Server:  corp-dns.corp.local
Address:  192.168.1.10

Name:    web.corp.local
Address:  192.168.1.50
```
