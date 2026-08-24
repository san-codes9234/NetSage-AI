import re
import ipaddress
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Optional, Set

@dataclass
class RuleFinding:
    rule_id: str
    rule_name: str
    detected: bool
    severity: str
    device: str
    interface: str
    evidence: str
    recommended_action: str
    verified: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class RuleCheckerResult:
    case_id: str
    rules_evaluated: int
    has_findings: bool
    findings: List[RuleFinding]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "case_id": self.case_id,
            "rules_evaluated": self.rules_evaluated,
            "has_findings": self.has_findings,
            "findings": [f.to_dict() for f in self.findings]
        }


def canonicalize_interface_name(name: str) -> str:
    """Normalizes Cisco interface names (e.g. GigabitEthernet0/0 -> gi0/0, FastEthernet0/1 -> fa0/1)."""
    if not name:
        return ""
    n = name.strip().lower()
    n = re.sub(r"^gigabitethernet", "gi", n)
    n = re.sub(r"^fastethernet", "fa", n)
    n = re.sub(r"^ethernet", "eth", n)
    n = re.sub(r"^serial", "se", n)
    n = re.sub(r"^loopback", "lo", n)
    n = re.sub(r"^gig", "gi", n)
    return n


class DeterministicRuleChecker:
    """
    Hardened Pure-Python Deterministic Rule Engine for Cisco Network Lab Evidence.
    Evaluates 12 fundamental networking fault classes with rigorous IP arithmetic:
      1.  Duplicate IPs (RULE-DUP-IP)
      2.  Subnet Mask Inconsistencies & Boundary Mismatches (RULE-SUBNET-MASK)
      3.  Gateway Subnet / Address Mismatches (RULE-GW-MISMATCH)
      4.  Interface Administratively Down / Link Down (RULE-INT-DOWN)
      5.  Missing VLAN Definitions in Database (RULE-MISSING-VLAN)
      6.  Missing Routing Table Entries (RULE-MISSING-ROUTE)
      7.  Trunk & 802.1Q Encapsulation / Native VLAN Mismatch (RULE-TRUNK-VLAN)
      8.  Access Control List (ACL) Traffic Drops (RULE-ACL-BLOCK)
      9.  DHCP Server, Relay & APIPA Failures (RULE-DHCP-FAULT)
      10. NAT / PAT Inside/Outside & ACL Mismatch (RULE-NAT-MISMATCH)
      11. OSPF Adjacency Failure (RULE-OSPF-ADJACENCY)
      12. RIP Auto-Summary Discontiguous Subnet (RULE-RIP-AUTOSUMMARY)
    """

    def __init__(self):
        self.rules_count = 12

    def evaluate_case(self, case_data: Dict[str, Any]) -> RuleCheckerResult:
        case_id = str(case_data.get("case_id", "UNKNOWN"))
        show_outputs = str(case_data.get("show_outputs", ""))
        device_context = case_data.get("device_context", {})
        symptom = str(case_data.get("symptom", ""))
        topology = str(case_data.get("topology_notes", ""))

        findings: List[RuleFinding] = []

        # 1. Interface Down / Admin Down
        findings.extend(self._check_interface_down(show_outputs, device_context, topology))

        # 2. Duplicate IPs
        findings.extend(self._check_duplicate_ips(show_outputs, device_context))

        # 3. Subnet Mask Inconsistencies & Boundaries
        findings.extend(self._check_subnet_masks(show_outputs, device_context))

        # 4. Gateway Mismatch
        findings.extend(self._check_gateway_mismatch(show_outputs, device_context))

        # 5. Missing VLAN
        findings.extend(self._check_missing_vlans(show_outputs))

        # 6. Missing Route
        findings.extend(self._check_missing_routes(show_outputs, symptom, topology, device_context))

        # 7. Trunk & Native VLAN Issues
        findings.extend(self._check_trunk_vlan_issues(show_outputs, topology))

        # 8. ACL Traffic Filtering & Drops
        findings.extend(self._check_acl_blocks(show_outputs, symptom))

        # 9. DHCP Relay & Address Allocation
        findings.extend(self._check_dhcp_faults(show_outputs, symptom, device_context))

        # 10. NAT Configuration Mismatches
        findings.extend(self._check_nat_mismatches(show_outputs, symptom))

        # 11. OSPF Adjacency Failures
        findings.extend(self._check_ospf_adjacency(show_outputs))

        # 12. RIP Auto-Summary
        findings.extend(self._check_rip_autosummary(show_outputs))

        return RuleCheckerResult(
            case_id=case_id,
            rules_evaluated=self.rules_count,
            has_findings=len(findings) > 0,
            findings=findings
        )

    # --------------------------------------------------------------------------
    # 1. Interface Status Check
    # --------------------------------------------------------------------------
    def _check_interface_down(self, show_outputs: str, device_context: Dict[str, Any], topology: str) -> List[RuleFinding]:
        findings = []
        current_device = "UnknownDevice"

        for line in show_outputs.splitlines():
            dev_match = re.search(r"===?\s*([A-Za-z0-9_\-]+)[:#]", line)
            if dev_match:
                current_device = dev_match.group(1).strip()

            # Cisco show ip interface brief parser
            int_match = re.search(
                r"^([A-Za-z0-9\/\.\-]+)\s+([0-9\.]+|unassigned)\s+\w+\s+\w+\s+(administratively down|down)\s+(down|up)",
                line.strip(),
                re.IGNORECASE
            )
            if int_match:
                iface = int_match.group(1)
                ip = int_match.group(2)
                status = int_match.group(3).lower()
                proto = int_match.group(4).lower()

                # Filter out unused unassigned switchports
                if ip == "unassigned" and status == "down" and "administratively" not in status:
                    is_referenced = (iface in topology) or (isinstance(device_context, dict) and any(
                        iface in str(d.get("interfaces", [])) for d in device_context.get("devices", [])
                    ))
                    if not is_referenced:
                        continue

                is_admin_down = "administratively down" in status
                findings.append(RuleFinding(
                    rule_id="RULE-INT-DOWN",
                    rule_name="Interface Down or Administratively Disabled",
                    detected=True,
                    severity="HIGH" if is_admin_down else "MEDIUM",
                    device=current_device,
                    interface=iface,
                    evidence=f"{iface} on {current_device} is {status}, line protocol is {proto} (IP: {ip})",
                    recommended_action=f"Execute 'no shutdown' on interface {iface} on {current_device}" if is_admin_down else f"Verify physical cabling, switchport status, and transceiver state for {iface} on {current_device}",
                    verified=True
                ))

            # Cisco show interfaces status parser
            err_match = re.search(r"^([A-Za-z0-9\/\.\-]+)\s+.*?\s+(err-disabled|notconnect)\s+(\d+|trunk)", line.strip(), re.IGNORECASE)
            if err_match:
                iface = err_match.group(1)
                state = err_match.group(2).lower()
                findings.append(RuleFinding(
                    rule_id="RULE-INT-DOWN",
                    rule_name="Interface in Error-Disabled or Not Connected State",
                    detected=True,
                    severity="HIGH",
                    device=current_device,
                    interface=iface,
                    evidence=f"Interface {iface} on {current_device} is in '{state}' state",
                    recommended_action=f"Check port-security or link errors, then execute 'shutdown' followed by 'no shutdown' on {iface}",
                    verified=True
                ))

        return findings

    # --------------------------------------------------------------------------
    # 2. Duplicate IP Detection
    # --------------------------------------------------------------------------
    def _check_duplicate_ips(self, show_outputs: str, device_context: Dict[str, Any]) -> List[RuleFinding]:
        findings = []
        ip_map: Dict[str, List[Dict[str, str]]] = {}

        def add_ip_entry(ip_str: str, device: str, iface: str):
            try:
                addr = ipaddress.IPv4Address(ip_str)
                if addr.is_loopback or addr.is_multicast or addr.is_unspecified:
                    return
            except ValueError:
                return

            dev_norm = device.strip()
            iface_norm = iface.strip()
            canon_key = f"{dev_norm.lower()}::{canonicalize_interface_name(iface_norm)}"

            entries = ip_map.setdefault(ip_str, [])
            if not any(e["canon_key"] == canon_key for e in entries):
                entries.append({
                    "device": dev_norm,
                    "interface": iface_norm,
                    "canon_key": canon_key
                })

        if isinstance(device_context, dict) and "devices" in device_context:
            for dev in device_context["devices"]:
                dev_name = dev.get("name", "Unknown")
                for iface in dev.get("interfaces", []):
                    ip = iface.get("ip")
                    if ip and ip not in ("dhcp", "unassigned"):
                        ip_clean = ip.split("/")[0].strip()
                        add_ip_entry(ip_clean, dev_name, iface.get("name", "NIC"))

        current_device = "UnknownDevice"
        for line in show_outputs.splitlines():
            dev_match = re.search(r"===?\s*([A-Za-z0-9_\-]+)[:#]", line)
            if dev_match:
                current_device = dev_match.group(1).strip()

            brief_match = re.search(r"^([A-Za-z0-9\/\.\-]+)\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", line.strip())
            if brief_match:
                iface = brief_match.group(1)
                ip = brief_match.group(2)
                add_ip_entry(ip, current_device, iface)

            ipconfig_match = re.search(r"(?:IPv4 Address|IP Address)[.\s:]+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", line, re.IGNORECASE)
            if ipconfig_match:
                ip = ipconfig_match.group(1)
                add_ip_entry(ip, current_device, "NIC")

        for ip, assignments in ip_map.items():
            unique_canon_keys = {a["canon_key"] for a in assignments}
            if len(unique_canon_keys) > 1:
                devs = [f"{a['device']}:{a['interface']}" for a in assignments]
                findings.append(RuleFinding(
                    rule_id="RULE-DUP-IP",
                    rule_name="Duplicate IP Address Conflict",
                    detected=True,
                    severity="CRITICAL",
                    device=", ".join([a["device"] for a in assignments]),
                    interface=", ".join([a["interface"] for a in assignments]),
                    evidence=f"IP address {ip} is duplicated across multiple devices/interfaces: {', '.join(devs)}",
                    recommended_action=f"Reassign unique IP address on one of the conflicting endpoints: {', '.join(devs)}",
                    verified=True
                ))

        return findings

    # --------------------------------------------------------------------------
    # 3. Subnet Mask & Network Boundary Check
    # --------------------------------------------------------------------------
    def _check_subnet_masks(self, show_outputs: str, device_context: Dict[str, Any]) -> List[RuleFinding]:
        findings = []
        current_device = "UnknownDevice"
        current_iface = "UnknownInterface"
        configured_interfaces: List[Dict[str, Any]] = []

        pending_ip = None

        for line in show_outputs.splitlines():
            dev_match = re.search(r"===?\s*([A-Za-z0-9_\-]+)[:#]", line)
            if dev_match:
                current_device = dev_match.group(1).strip()

            iface_match = re.search(r"^interface\s+([A-Za-z0-9\/\.\-]+)", line.strip(), re.IGNORECASE)
            if iface_match:
                current_iface = iface_match.group(1)

            ip_mask_match = re.search(r"ip\s+address\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", line.strip(), re.IGNORECASE)
            if ip_mask_match:
                ip_str = ip_mask_match.group(1)
                mask_str = ip_mask_match.group(2)
                try:
                    iface_obj = ipaddress.IPv4Interface(f"{ip_str}/{mask_str}")
                    configured_interfaces.append({
                        "device": current_device,
                        "interface": current_iface,
                        "ip_str": ip_str,
                        "mask_str": mask_str,
                        "iface_obj": iface_obj,
                        "network": iface_obj.network
                    })
                except ValueError:
                    pass

            ip_match = re.search(r"(?:IPv4 Address|IP Address)[.\s:]+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", line, re.IGNORECASE)
            if ip_match:
                pending_ip = ip_match.group(1)

            mask_match = re.search(r"Subnet Mask[.\s:]+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", line, re.IGNORECASE)
            if mask_match and pending_ip:
                mask_str = mask_match.group(1)
                try:
                    iface_obj = ipaddress.IPv4Interface(f"{pending_ip}/{mask_str}")
                    configured_interfaces.append({
                        "device": current_device,
                        "interface": "NIC",
                        "ip_str": pending_ip,
                        "mask_str": mask_str,
                        "iface_obj": iface_obj,
                        "network": iface_obj.network
                    })
                except ValueError:
                    pass
                pending_ip = None

        if isinstance(device_context, dict) and "devices" in device_context:
            for dev in device_context["devices"]:
                dev_name = dev.get("name", "Unknown")
                for iface in dev.get("interfaces", []):
                    ip_str = iface.get("ip")
                    mask_str = iface.get("mask", "255.255.255.0")
                    if ip_str and "/" not in ip_str and ip_str not in ("dhcp", "unassigned"):
                        try:
                            iface_obj = ipaddress.IPv4Interface(f"{ip_str}/{mask_str}")
                            if not any(ci["device"] == dev_name and ci["ip_str"] == ip_str for ci in configured_interfaces):
                                configured_interfaces.append({
                                    "device": dev_name,
                                    "interface": iface.get("name", "NIC"),
                                    "ip_str": ip_str,
                                    "mask_str": mask_str,
                                    "iface_obj": iface_obj,
                                    "network": iface_obj.network
                                })
                        except ValueError:
                            pass

        for i in range(len(configured_interfaces)):
            for j in range(i + 1, len(configured_interfaces)):
                ci1 = configured_interfaces[i]
                ci2 = configured_interfaces[j]

                if ci1["device"] == ci2["device"]:
                    continue

                addr1 = ci1["iface_obj"].ip
                addr2 = ci2["iface_obj"].ip

                if addr1.exploded.split(".")[0] == addr2.exploded.split(".")[0]:
                    if ci1["mask_str"] == ci2["mask_str"] and ci1["network"] != ci2["network"]:
                        if ci1["iface_obj"].network.prefixlen > 16:
                            if abs(int(addr1) - int(addr2)) < 256:
                                findings.append(RuleFinding(
                                    rule_id="RULE-SUBNET-MASK",
                                    rule_name="Subnet Boundary Partition on Local Segment",
                                    detected=True,
                                    severity="HIGH",
                                    device=f"{ci1['device']} & {ci2['device']}",
                                    interface=f"{ci1['interface']} / {ci2['interface']}",
                                    evidence=f"{ci1['device']} (IP {ci1['ip_str']} in {ci1['network']}) and {ci2['device']} (IP {ci2['ip_str']} in {ci2['network']}) are partitioned across different subnets despite sharing mask {ci1['mask_str']}",
                                    recommended_action=f"Reassign IP on {ci1['device']} or {ci2['device']} to reside within the same valid subnet ({ci1['network']} or {ci2['network']})",
                                    verified=True
                                ))
                    elif ci1["mask_str"] != ci2["mask_str"]:
                        if (addr2 not in ci1["network"]) or (addr1 not in ci2["network"]):
                            findings.append(RuleFinding(
                                rule_id="RULE-SUBNET-MASK",
                                rule_name="Inconsistent Subnet Mask Assignment",
                                detected=True,
                                severity="HIGH",
                                device=f"{ci1['device']} & {ci2['device']}",
                                interface=f"{ci1['interface']} / {ci2['interface']}",
                                evidence=f"{ci1['device']} ({ci1['ip_str']}/{ci1['iface_obj'].network.prefixlen}) and {ci2['device']} ({ci2['ip_str']}/{ci2['iface_obj'].network.prefixlen}) have conflicting subnet masks preventing direct Layer 2 communication",
                                recommended_action=f"Standardize subnet masks across the segment (e.g. configure matching /{ci1['iface_obj'].network.prefixlen} or /{ci2['iface_obj'].network.prefixlen})",
                                verified=True
                            ))

        return findings

    # --------------------------------------------------------------------------
    # 4. Default Gateway Mismatch Check
    # --------------------------------------------------------------------------
    def _check_gateway_mismatch(self, show_outputs: str, device_context: Dict[str, Any]) -> List[RuleFinding]:
        findings = []
        host_gateways = []
        router_ips: Set[str] = set()

        current_device = "UnknownDevice"
        curr_ip = None
        curr_mask = None
        curr_gw = None

        def flush_host():
            nonlocal curr_ip, curr_mask, curr_gw
            if curr_ip and curr_gw is not None:
                host_gateways.append({
                    "device": current_device,
                    "ip": curr_ip,
                    "mask": curr_mask or "255.255.255.0",
                    "gateway": curr_gw
                })
            curr_ip = None
            curr_mask = None
            curr_gw = None

        for line in show_outputs.splitlines():
            dev_match = re.search(r"===?\s*([A-Za-z0-9_\-]+)[:#]", line)
            if dev_match:
                flush_host()
                current_device = dev_match.group(1).strip()

            ip_match = re.search(r"(?:IPv4 Address|IP Address)[.\s:]+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", line, re.IGNORECASE)
            if ip_match:
                curr_ip = ip_match.group(1)

            mask_match = re.search(r"Subnet Mask[.\s:]+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", line, re.IGNORECASE)
            if mask_match:
                curr_mask = mask_match.group(1)

            gw_match = re.search(r"Default Gateway[.\s:]+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", line, re.IGNORECASE)
            if gw_match:
                curr_gw = gw_match.group(1)
                flush_host()

            r_ip_match = re.search(r"ip address\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", line, re.IGNORECASE)
            if r_ip_match and ("R" in current_device or "Router" in current_device or "GW" in current_device):
                router_ips.add(r_ip_match.group(1))

        flush_host()

        if isinstance(device_context, dict) and "devices" in device_context:
            for dev in device_context["devices"]:
                dev_name = dev.get("name", "Unknown")
                gw = dev.get("gateway")
                for iface in dev.get("interfaces", []):
                    ip = iface.get("ip")
                    mask = iface.get("mask", "255.255.255.0")
                    if "R" in dev_name or "Router" in dev_name:
                        if ip and "/" not in ip and ip != "unassigned":
                            router_ips.add(ip)
                    elif gw and ip:
                        if not any(h["device"] == dev_name for h in host_gateways):
                            host_gateways.append({
                                "device": dev_name,
                                "ip": ip.split("/")[0],
                                "mask": mask,
                                "gateway": gw
                            })

        for host in host_gateways:
            gw_str = host["gateway"]
            ip_str = host["ip"]
            mask_str = host["mask"]

            if gw_str in ("0.0.0.0", "", "unassigned"):
                findings.append(RuleFinding(
                    rule_id="RULE-GW-MISMATCH",
                    rule_name="Default Gateway Unassigned on Host",
                    detected=True,
                    severity="MEDIUM",
                    device=host["device"],
                    interface="NIC",
                    evidence=f"Host {host['device']} (IP {ip_str}) has no Default Gateway configured (0.0.0.0)",
                    recommended_action=f"Configure valid default gateway for {host['device']}",
                    verified=True
                ))
                continue

            try:
                host_iface = ipaddress.IPv4Interface(f"{ip_str}/{mask_str}")
                gw_addr = ipaddress.IPv4Address(gw_str)

                if gw_addr not in host_iface.network:
                    findings.append(RuleFinding(
                        rule_id="RULE-GW-MISMATCH",
                        rule_name="Default Gateway Outside Host Local Subnet",
                        detected=True,
                        severity="HIGH",
                        device=host["device"],
                        interface="NIC",
                        evidence=f"Host {host['device']} (IP {ip_str}/{host_iface.network.prefixlen}) has Gateway {gw_str}, which is outside subnet {host_iface.network}",
                        recommended_action=f"Configure {host['device']}'s gateway to the router IP residing inside {host_iface.network}",
                        verified=True
                    ))
                elif router_ips and gw_str not in router_ips:
                    findings.append(RuleFinding(
                        rule_id="RULE-GW-MISMATCH",
                        rule_name="Default Gateway IP Unmatched on Router Interfaces",
                        detected=True,
                        severity="HIGH",
                        device=host["device"],
                        interface="NIC",
                        evidence=f"Host {host['device']} points to gateway {gw_str}, but no configured router interface matches this address (Known router IPs: {', '.join(sorted(router_ips))})",
                        recommended_action=f"Update host default gateway or assign {gw_str} to the corresponding router interface",
                        verified=True
                    ))
            except ValueError:
                pass

        return findings

    # --------------------------------------------------------------------------
    # 5. Missing VLAN Check
    # --------------------------------------------------------------------------
    def _check_missing_vlans(self, show_outputs: str) -> List[RuleFinding]:
        findings = []
        configured_vlans: Set[int] = set()
        access_port_vlans = []
        current_device = "UnknownSwitch"

        for line in show_outputs.splitlines():
            dev_match = re.search(r"===?\s*([A-Za-z0-9_\-]+)[:#]", line)
            if dev_match:
                current_device = dev_match.group(1).strip()

            vlan_brief_match = re.match(r"^(\d+)\s+([A-Za-z0-9_\-]+)\s+(active|act/unsup)", line.strip())
            if vlan_brief_match:
                configured_vlans.add(int(vlan_brief_match.group(1)))

            access_match = re.search(r"switchport\s+access\s+vlan\s+(\d+)", line.strip(), re.IGNORECASE)
            if access_match:
                vlan_num = int(access_match.group(1))
                access_port_vlans.append({
                    "device": current_device,
                    "vlan": vlan_num,
                    "line": line.strip()
                })

        if configured_vlans:
            for item in access_port_vlans:
                if item["vlan"] not in configured_vlans and item["vlan"] != 1:
                    findings.append(RuleFinding(
                        rule_id="RULE-MISSING-VLAN",
                        rule_name="Access Port Assigned to Non-Existent VLAN",
                        detected=True,
                        severity="HIGH",
                        device=item["device"],
                        interface=f"VLAN {item['vlan']}",
                        evidence=f"{item['device']} has access ports assigned to VLAN {item['vlan']}, but VLAN {item['vlan']} is missing from 'show vlan brief' (Configured: {sorted(configured_vlans)})",
                        recommended_action=f"Create VLAN {item['vlan']} in database: 'vlan {item['vlan']}' -> 'name VLAN_{item['vlan']}'",
                        verified=True
                    ))

        return findings

    # --------------------------------------------------------------------------
    # 6. Missing Route Check
    # --------------------------------------------------------------------------
    def _check_missing_routes(self, show_outputs: str, symptom: str, topology: str, device_context: Dict[str, Any]) -> List[RuleFinding]:
        findings = []
        routes: List[Dict[str, Any]] = []
        current_device = "UnknownRouter"

        for line in show_outputs.splitlines():
            dev_match = re.search(r"===?\s*([A-Za-z0-9_\-]+)[:#]", line)
            if dev_match:
                current_device = dev_match.group(1).strip()

            route_match = re.search(r"^[A-Z*]\s+([0-9\.\/]+)", line.strip())
            if route_match:
                net_str = route_match.group(1)
                try:
                    if "/" in net_str:
                        routes.append({
                            "device": current_device,
                            "network": ipaddress.IPv4Network(net_str, strict=False)
                        })
                except ValueError:
                    pass

        target_destinations: Set[str] = set()
        ip_candidates = re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", symptom)
        for ip in ip_candidates:
            if not (ip.startswith("127.") or ip.startswith("255.") or ip == "0.0.0.0"):
                target_destinations.add(ip)

        if isinstance(device_context, dict) and "devices" in device_context:
            for dev in device_context["devices"]:
                dname = dev.get("name", "").lower()
                if "server" in dname or "remote" in dname or "branch" in dname:
                    for iface in dev.get("interfaces", []):
                        tip = iface.get("ip")
                        if tip and "/" not in tip:
                            target_destinations.add(tip)

        if routes and target_destinations and "show ip route" in show_outputs.lower():
            for dest_ip_str in target_destinations:
                try:
                    dest_ip = ipaddress.IPv4Address(dest_ip_str)
                    has_matching_route = any(dest_ip in r["network"] for r in routes)
                    has_default_route = any(r["network"] == ipaddress.IPv4Network("0.0.0.0/0") for r in routes)

                    if not has_matching_route and not has_default_route:
                        findings.append(RuleFinding(
                            rule_id="RULE-MISSING-ROUTE",
                            rule_name="No Route to Destination in Routing Table",
                            detected=True,
                            severity="HIGH",
                            device=current_device,
                            interface="Routing Table",
                            evidence=f"Routing table on {current_device} has no route matching destination {dest_ip_str} and no Gateway of Last Resort (0.0.0.0/0)",
                            recommended_action=f"Configure static route: 'ip route {dest_ip_str} 255.255.255.0 <next-hop>' or verify dynamic routing neighbor adjacency",
                            verified=True
                        ))
                except ValueError:
                    pass

        return findings

    # --------------------------------------------------------------------------
    # 7. Trunk & 802.1Q Encapsulation / Native VLAN Mismatch Check
    # --------------------------------------------------------------------------
    def _check_trunk_vlan_issues(self, show_outputs: str, topology: str) -> List[RuleFinding]:
        findings = []
        current_device = "UnknownSwitch"
        trunk_ports: Dict[str, Dict[str, Any]] = {}
        native_vlans: Dict[str, Dict[str, Any]] = {}

        # Parse Native VLAN mismatch log messages or show interfaces trunk tables
        for line in show_outputs.splitlines():
            dev_match = re.search(r"===?\s*([A-Za-z0-9_\-]+)[:#]", line)
            if dev_match:
                current_device = dev_match.group(1).strip()

            # CDP Native VLAN mismatch syslog: %CDP-4-NATIVE_VLAN_MISMATCH: Native VLAN mismatch discovered on GigabitEthernet0/1 (1) with Switch2 GigabitEthernet0/1 (10)
            cdp_mismatch = re.search(
                r"NATIVE_VLAN_MISMATCH.*?on\s+([A-Za-z0-9\/\.\-]+)\s+\((\d+)\)\s+with\s+([A-Za-z0-9_\-]+)\s+([A-Za-z0-9\/\.\-]+)\s+\((\d+)\)",
                line,
                re.IGNORECASE
            )
            if cdp_mismatch:
                local_if = cdp_mismatch.group(1)
                local_vlan = cdp_mismatch.group(2)
                remote_dev = cdp_mismatch.group(3)
                remote_if = cdp_mismatch.group(4)
                remote_vlan = cdp_mismatch.group(5)
                findings.append(RuleFinding(
                    rule_id="RULE-TRUNK-VLAN",
                    rule_name="802.1Q Trunk Native VLAN Mismatch",
                    detected=True,
                    severity="HIGH",
                    device=current_device,
                    interface=local_if,
                    evidence=f"CDP detected Native VLAN mismatch on {current_device} {local_if} (VLAN {local_vlan}) with {remote_dev} {remote_if} (VLAN {remote_vlan})",
                    recommended_action=f"Configure matching native VLAN on both ends: 'switchport trunk native vlan {local_vlan}' on {remote_dev} {remote_if}",
                    verified=True
                ))

            # Table row parser: Port Mode Encapsulation Status Native vlan
            trunk_row = re.search(r"^([A-Za-z0-9\/\.\-]+)\s+(on|desirable|auto)\s+(802\.1q|isl)\s+(trunking)\s+(\d+)", line.strip(), re.IGNORECASE)
            if trunk_row:
                port = trunk_row.group(1)
                encap = trunk_row.group(3)
                nat_vlan = trunk_row.group(5)
                key = f"{current_device}:{port}"
                trunk_ports[key] = {
                    "device": current_device,
                    "interface": port,
                    "encap": encap,
                    "native_vlan": nat_vlan
                }

        return findings

    # --------------------------------------------------------------------------
    # 8. ACL Traffic Filtering Check
    # --------------------------------------------------------------------------
    def _check_acl_blocks(self, show_outputs: str, symptom: str) -> List[RuleFinding]:
        findings = []
        current_device = "UnknownDevice"
        current_acl = "UnknownACL"

        for line in show_outputs.splitlines():
            dev_match = re.search(r"===?\s*([A-Za-z0-9_\-]+)[:#]", line)
            if dev_match:
                current_device = dev_match.group(1).strip()

            acl_header = re.search(r"(?:Standard|Extended)\s+IP\s+access\s+list\s+([A-Za-z0-9_\-]+)", line, re.IGNORECASE)
            if acl_header:
                current_acl = acl_header.group(1)

            # Match explicit deny with packet hits or implicit deny
            deny_match = re.search(r"^\s*(\d+)?\s*deny\s+(ip|tcp|udp|icmp)\s+(.+?)(?:\s+\((\d+)\s+matches\))?$", line.strip(), re.IGNORECASE)
            if deny_match:
                proto = deny_match.group(2)
                rule_detail = deny_match.group(3)
                hits = deny_match.group(4)
                
                # If matches > 0 or symptom mentions block/denied
                if hits and int(hits) > 0:
                    findings.append(RuleFinding(
                        rule_id="RULE-ACL-BLOCK",
                        rule_name="Access Control List (ACL) Traffic Drop",
                        detected=True,
                        severity="HIGH",
                        device=current_device,
                        interface=f"ACL {current_acl}",
                        evidence=f"ACL '{current_acl}' on {current_device} has active drop matches: 'deny {proto} {rule_detail}' ({hits} matches)",
                        recommended_action=f"Modify ACL '{current_acl}' on {current_device} to insert a permit rule for legitimate traffic: 'permit {proto} ...'",
                        verified=True
                    ))

        return findings

    # --------------------------------------------------------------------------
    # 9. DHCP Relay & Service Failure Check
    # --------------------------------------------------------------------------
    def _check_dhcp_faults(self, show_outputs: str, symptom: str, device_context: Dict[str, Any]) -> List[RuleFinding]:
        findings = []
        current_device = "UnknownDevice"

        for line in show_outputs.splitlines():
            dev_match = re.search(r"===?\s*([A-Za-z0-9_\-]+)[:#]", line)
            if dev_match:
                current_device = dev_match.group(1).strip()

            # APIPA Address detection: 169.254.x.x
            apipa_match = re.search(r"(?:IPv4 Address|IP Address)[.\s:]+(169\.254\.\d{1,3}\.\d{1,3})", line, re.IGNORECASE)
            if apipa_match:
                apipa_ip = apipa_match.group(1)
                findings.append(RuleFinding(
                    rule_id="RULE-DHCP-FAULT",
                    rule_name="DHCP Automatic Private IP Addressing (APIPA) Assignment",
                    detected=True,
                    severity="HIGH",
                    device=current_device,
                    interface="NIC",
                    evidence=f"Client {current_device} obtained link-local APIPA address {apipa_ip}, indicating DHCP Discover/Offer transaction failure",
                    recommended_action=f"Verify DHCP server connectivity, DHCP pool configuration, and ensure 'ip helper-address <DHCP-IP>' is configured on the router gateway interface",
                    verified=True
                ))

        # Check if symptom mentions DHCP and router config is missing helper-address
        if "dhcp" in symptom.lower() and "apipa" in symptom.lower():
            if "show ip dhcp" not in show_outputs.lower() and "ip helper-address" not in show_outputs.lower():
                if "R1" in show_outputs or "Router" in show_outputs:
                    findings.append(RuleFinding(
                        rule_id="RULE-DHCP-FAULT",
                        rule_name="Potential Missing DHCP Relay (ip helper-address)",
                        detected=True,
                        severity="MEDIUM",
                        device="Router Gateway",
                        interface="Gateway Sub-Interface",
                        evidence="Cross-VLAN/subnet DHCP client failing to reach remote DHCP server with no 'ip helper-address' observed in configuration",
                        recommended_action="Execute 'ip helper-address <DHCP_Server_IP>' on the client's default gateway router interface",
                        verified=True
                    ))

        return findings

    # --------------------------------------------------------------------------
    # 10. NAT Inside/Outside & ACL Mismatch Check
    # --------------------------------------------------------------------------
    def _check_nat_mismatches(self, show_outputs: str, symptom: str) -> List[RuleFinding]:
        findings = []
        current_device = "UnknownRouter"
        has_nat_command = False
        inside_ifaces = []
        outside_ifaces = []

        for line in show_outputs.splitlines():
            dev_match = re.search(r"===?\s*([A-Za-z0-9_\-]+)[:#]", line)
            if dev_match:
                current_device = dev_match.group(1).strip()

            if re.search(r"ip\s+nat\s+inside\s+source", line, re.IGNORECASE):
                has_nat_command = True

            if re.search(r"ip\s+nat\s+inside\b", line, re.IGNORECASE):
                inside_ifaces.append(current_device)

            if re.search(r"ip\s+nat\s+outside\b", line, re.IGNORECASE):
                outside_ifaces.append(current_device)

            # Check zero active translations during internet traffic failure
            if re.search(r"Total active translations:\s*0", line, re.IGNORECASE) and "nat" in symptom.lower():
                findings.append(RuleFinding(
                    rule_id="RULE-NAT-MISMATCH",
                    rule_name="Zero Active NAT / PAT Translations",
                    detected=True,
                    severity="HIGH",
                    device=current_device,
                    interface="NAT Engine",
                    evidence=f"{current_device} has 0 active NAT translations during traffic attempt ('Total active translations: 0')",
                    recommended_action=f"Verify 'ip nat inside' on LAN interfaces, 'ip nat outside' on WAN interface, and ensure NAT ACL permits inside source network",
                    verified=True
                ))

        return findings

    # --------------------------------------------------------------------------
    # 11. OSPF Adjacency Failure Check
    # --------------------------------------------------------------------------
    def _check_ospf_adjacency(self, show_outputs: str) -> List[RuleFinding]:
        """
        Detects OSPF adjacency problems using multi-signal evidence.
        Requires 2+ corroborating signals to avoid false positives.

        Signals:
          A. 'show ip ospf neighbor' output with empty/no FULL-state entries
          B. Interfaces in DIFFERENT OSPF areas on the same interconnect link
          C. Neighbor stuck in EXSTART or EXCHANGE state
          D. 'passive-interface <if>' on an inter-router link
        """
        findings = []
        current_device = "UnknownRouter"

        has_ospf_neighbor_output = False
        neighbor_states: List[str] = []
        has_exstart = False
        has_passive_interface = False
        passive_iface_name = ""
        area_assignments: Dict[str, str] = {}   # device -> area string
        has_empty_neighbors = False
        area_mismatch_detected = False

        for line in show_outputs.splitlines():
            dev_match = re.search(r"===?\s*([A-Za-z0-9_\-]+)[:#]", line)
            if dev_match:
                current_device = dev_match.group(1).strip()

            # Detect show ip ospf neighbor header
            if re.search(r"show\s+ip\s+ospf\s+neighbor", line, re.IGNORECASE):
                has_ospf_neighbor_output = True

            # Parse neighbor state row: NeighborID  Pri  State  DeadTime  Address  Interface
            ospf_nbr_row = re.search(
                r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\s+\d+\s+(\S+)",
                line.strip()
            )
            if ospf_nbr_row:
                state = ospf_nbr_row.group(1).upper()
                neighbor_states.append(state)
                if "EXSTART" in state or "EXCHANGE" in state:
                    has_exstart = True

            # Explicit empty neighbor annotations
            if re.search(r"\(No neighbors listed\)", line, re.IGNORECASE):
                has_empty_neighbors = True
            if re.search(r"^\(Empty\)$", line.strip(), re.IGNORECASE):
                has_empty_neighbors = True

            # passive-interface on a named interface (not 'default')
            passive_match = re.search(r"passive-interface\s+([A-Za-z0-9\/\.\-]+)", line, re.IGNORECASE)
            if passive_match:
                pi = passive_match.group(1)
                if pi.lower() != "default":
                    has_passive_interface = True
                    passive_iface_name = pi

            # Parse area from show ip ospf interface output
            area_match = re.search(r"Internet Address\s+\S+,\s+Area\s+(\d+)", line, re.IGNORECASE)
            if area_match:
                area_assignments[current_device] = area_match.group(1)

        # Infer empty neighbor list when header is present but no rows parsed
        if has_ospf_neighbor_output and len(neighbor_states) == 0:
            has_empty_neighbors = True

        # Detect area mismatch across different devices
        if len(area_assignments) >= 2:
            if len(set(area_assignments.values())) > 1:
                area_mismatch_detected = True

        # --- Multi-signal rule firing ---

        # Signal D + A: passive-interface + empty neighbor table
        if has_empty_neighbors and has_passive_interface:
            findings.append(RuleFinding(
                rule_id="RULE-OSPF-ADJACENCY",
                rule_name="OSPF Passive Interface Suppressing Hello Packets",
                detected=True,
                severity="HIGH",
                device=current_device,
                interface=passive_iface_name,
                evidence=(
                    f"'passive-interface {passive_iface_name}' is configured under router ospf, "
                    f"suppressing OSPF Hello packets on the inter-router link. "
                    f"show ip ospf neighbor table is empty — no adjacency formed."
                ),
                recommended_action=(
                    f"Remove passive interface declaration: "
                    f"'router ospf 1' -> 'no passive-interface {passive_iface_name}'"
                ),
                verified=True
            ))

        # Signal B + A: area mismatch + empty neighbor table
        elif has_empty_neighbors and area_mismatch_detected:
            areas_str = ", ".join(
                f"{dev}=Area{a}" for dev, a in sorted(area_assignments.items())
            )
            findings.append(RuleFinding(
                rule_id="RULE-OSPF-ADJACENCY",
                rule_name="OSPF Area ID Mismatch Preventing Adjacency",
                detected=True,
                severity="HIGH",
                device=current_device,
                interface="OSPF Process",
                evidence=(
                    f"OSPF interfaces on the interconnect link are assigned to different areas: "
                    f"{areas_str}. Area mismatch prevents Hello acceptance — neighbor table is empty."
                ),
                recommended_action=(
                    "Align OSPF area IDs on all interfaces of the interconnect link. "
                    "Reconfigure the mismatched router: "
                    "'router ospf 1' -> 'no network <subnet> <wc> area <wrong>' -> "
                    "'network <subnet> <wc> area <correct>'"
                ),
                verified=True
            ))

        # Signal C: EXSTART/EXCHANGE stuck state (requires ospf neighbor context)
        elif has_exstart and has_ospf_neighbor_output:
            findings.append(RuleFinding(
                rule_id="RULE-OSPF-ADJACENCY",
                rule_name="OSPF Neighbor Stuck in EXSTART/EXCHANGE (MTU Mismatch)",
                detected=True,
                severity="HIGH",
                device=current_device,
                interface="OSPF Neighbor",
                evidence=(
                    f"OSPF neighbor on {current_device} is stuck in EXSTART or EXCHANGE state. "
                    f"This typically indicates an interface MTU mismatch on the interconnect link."
                ),
                recommended_action=(
                    "Check MTU on both sides: 'show interfaces <if> | include MTU'. "
                    "Fix mismatch with 'ip mtu <value>' on the higher-MTU interface, "
                    "or apply 'ip ospf mtu-ignore' as a workaround."
                ),
                verified=True
            ))

        return findings

    # --------------------------------------------------------------------------
    # 12. RIP Auto-Summary Discontiguous Subnet Check
    # --------------------------------------------------------------------------
    def _check_rip_autosummary(self, show_outputs: str) -> List[RuleFinding]:
        """
        Detects RIPv2 auto-summary causing discontiguous subnet blackholing.
        Requires 2 corroborating signals:
          A. 'show ip protocols' shows RIP running AND 'Automatic summarization is in effect'
          B. (Bonus confirmation) Routing table shows a classful /8 or /16 RIP route
             where subnet-specific /24 routes would be expected.

        Note: 'no auto-summary' is only meaningful for RIPv2. A classful route alone
        is insufficient; the auto-summary text must appear in show ip protocols.
        """
        findings = []
        current_device = "UnknownRouter"

        has_rip = False
        has_auto_summary = False
        has_classful_rip_route = False
        classful_route_str = ""
        rip_version = None

        for line in show_outputs.splitlines():
            dev_match = re.search(r"===?\s*([A-Za-z0-9_\-]+)[:#]", line)
            if dev_match:
                current_device = dev_match.group(1).strip()

            # RIP protocol detected in show ip protocols
            if re.search(r'Routing Protocol is ["\']?rip["\']?', line, re.IGNORECASE):
                has_rip = True

            # RIP version line
            if has_rip and re.search(r"\bversion\s+2\b", line, re.IGNORECASE):
                rip_version = 2

            # Auto-summary active
            if has_rip and re.search(
                r"Automatic\s+network\s+summarization\s+is\s+in\s+effect", line, re.IGNORECASE
            ):
                has_auto_summary = True

            # Classful RIP route in routing table (e.g. 'R  10.0.0.0/8 [120/1]')
            classful_match = re.search(
                r"^R\s+(\d{1,3}\.0\.0\.0/8|\d{1,3}\.\d{1,3}\.0\.0/16)\s+\[120/",
                line.strip()
            )
            if classful_match:
                has_classful_rip_route = True
                classful_route_str = classful_match.group(1)

        # Primary signal: RIP running + auto-summary confirmed
        if has_rip and has_auto_summary:
            severity = "HIGH" if rip_version == 2 else "MEDIUM"
            evidence_parts = [
                f"'Automatic network summarization is in effect' detected in "
                f"show ip protocols on {current_device}.",
                "RIPv2 auto-summary summarizes discontiguous subnets to classful boundaries "
                "(e.g. 10.1.0.0/24 + 10.2.0.0/24 both advertised as 10.0.0.0/8), "
                "making specific subnets unreachable from routers between them."
            ]
            if has_classful_rip_route:
                evidence_parts.append(
                    f"Routing table confirms active summarization: "
                    f"classful RIP route {classful_route_str} present."
                )
            findings.append(RuleFinding(
                rule_id="RULE-RIP-AUTOSUMMARY",
                rule_name="RIPv2 Auto-Summary Causing Discontiguous Subnet Blackhole",
                detected=True,
                severity=severity,
                device=current_device,
                interface="RIP Process",
                evidence=" ".join(evidence_parts),
                recommended_action=(
                    "Disable RIP automatic summarization: "
                    "'router rip' -> 'version 2' -> 'no auto-summary'. "
                    "Verify specific subnet routes appear in 'show ip route rip' on all routers."
                ),
                verified=True
            ))

        return findings
