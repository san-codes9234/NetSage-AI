# Cisco Packet Tracer Lab: CASE-WLAN-001
## Wireless Laptop Pre-Shared Key (WPA2-PSK) Passphrase Mismatch

### 1. Topology Diagram
```text
[ Laptop-1 ] ~~~ (Wireless 2.4GHz) ~~~ [ Cisco Lightweight AP / Router ] ---- [ Switch S1 ]
```

### 2. Device Port Allocations & Addressing
- **Access Point / Wireless Router**: SSID `Corp_Secure`, Security `WPA2-PSK (AES)`, Key `Cisco12345`
- **Laptop-1 Wireless Adapter**: Configured with SSID `Corp_Secure`, Key `Cisc012345` (Typo in passphrase)

### 3. Fault Condition
Laptop fails 4-way WPA2 handshake due to invalid pre-shared key. Association state remains disconnected.

### 4. Raw CLI / Interface State Evidence
```text
=== Laptop-1: netsh wlan show interfaces ===
    State                   : disconnected
    Radio status            : Hardware On, Software On
    SSID                    : Corp_Secure
    Authentication          : WPA2-Personal
    Cipher                  : CCMP
    Connection mode         : Profile
    Reason                  : 802.1X/WPA authentication failed (Key Mismatch)

=== PC: ipconfig ===
FastEthernet0 Connection:
   IPv4 Address. . . . . . . . . . . : 0.0.0.0
   Default Gateway . . . . . . . . . : 0.0.0.0
```

### 5. Verified Remediation Command
```text
Laptop-1 > Wireless Settings > Security > Key: Cisco12345
```

### 6. Post-Remediation Verification Output
```text
=== Laptop-1: netsh wlan show interfaces ===
    State                   : connected
    SSID                    : Corp_Secure
    Signal                  : 98%

=== Laptop-1: ipconfig ===
   IPv4 Address. . . . . . . . . . . : 192.168.1.108
   Subnet Mask . . . . . . . . . . . : 255.255.255.0
   Default Gateway . . . . . . . . . : 192.168.1.1

=== Laptop-1: ping 192.168.1.1 ===
Reply from 192.168.1.1: bytes=32 time=2ms TTL=255
```
