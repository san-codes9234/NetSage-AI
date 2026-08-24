import re
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict

@dataclass
class CommandCoverage:
    command: str
    category: str
    status: str  # "PRESENT" or "MISSING"
    description: str
    detected_snippet: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class EvidenceValidator:
    """
    Validates user-supplied Cisco IOS CLI evidence to identify which commands
    are present and which diagnostic evidence is missing.
    """

    SUPPORTED_COMMANDS = [
        {
            "id": "show_ip_int_brief",
            "command": "show ip interface brief",
            "category": "Layer 1 / Layer 3 Interface State",
            "description": "Checks physical up/down and administrative status of device interfaces.",
            "patterns": [
                r"show\s+ip\s+int(?:erface)?\s+br(?:ief)?",
                r"(?:FastEthernet|GigabitEthernet|Gig|Fa|Gi|Serial|Vlan\d+|Loopback\d+)[A-Za-z0-9\/\.\-]*\s+.*?(?:administratively down|down|up)\s+(?:down|up)",
                r"\b(?:administratively down|err-disabled)\b"
            ]
        },
        {
            "id": "show_interfaces_trunk",
            "command": "show interfaces trunk",
            "category": "Layer 2 802.1Q Trunking",
            "description": "Verifies trunk encapsulation, native VLAN, and allowed VLANs.",
            "patterns": [
                r"show\s+int(?:erfaces)?\s+trunk",
                r"Port\s+Mode\s+Encapsulation\s+Status\s+Native\s+vlan",
                r"(?:Fa|Gi|Eth)\d+[\/\d]*\s+(?:on|desirable|auto)\s+(?:802\.1q|isl)\s+(?:trunking|not-trunking)"
            ]
        },
        {
            "id": "show_vlan_brief",
            "command": "show vlan brief",
            "category": "Layer 2 VLAN Database",
            "description": "Verifies VLAN database existence and access port assignments.",
            "patterns": [
                r"show\s+vlan(?:\s+br(?:ief)?)?",
                r"VLAN\s+Name\s+Status\s+Ports",
                r"^\d+\s+[A-Za-z0-9_\-]+\s+(?:active|act\/unsup)"
            ]
        },
        {
            "id": "show_ip_route",
            "command": "show ip route",
            "category": "Layer 3 Routing Table",
            "description": "Inspects static and dynamic routing prefixes and Gateway of Last Resort.",
            "patterns": [
                r"show\s+ip\s+ro(?:ute)?",
                r"Gateway\s+of\s+last\s+resort",
                r"^[A-Z*]\s+\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}"
            ]
        },
        {
            "id": "show_running_config",
            "command": "show running-config",
            "category": "Configuration State",
            "description": "Detailed device running configuration including interface sub-commands and routing processes.",
            "patterns": [
                r"show\s+run(?:ning-config)?",
                r"Building configuration\.\.\.",
                r"Current configuration\s+:\s+\d+\s+bytes",
                r"!\s+version\s+\d+\.\d+"
            ]
        },
        {
            "id": "show_access_lists",
            "command": "show access-lists",
            "category": "Layer 3/4 Security Filtering",
            "description": "Lists standard and extended ACLs, rule entries, and match/drop counters.",
            "patterns": [
                r"show\s+(?:ip\s+)?access-lists?",
                r"(?:Standard|Extended)\s+IP\s+access\s+list\s+\w+",
                r"^\s*\d+\s+(?:permit|deny)\s+"
            ]
        },
        {
            "id": "show_ip_dhcp",
            "command": "show ip dhcp binding / pool",
            "category": "Layer 7 DHCP Services",
            "description": "Verifies leased IP addresses, pools, and DHCP exclusions.",
            "patterns": [
                r"show\s+ip\s+dhcp\s+(?:binding|pool|server)",
                r"ip\s+dhcp\s+pool\s+\w+",
                r"Bindings\s+from\s+all\s+pools",
                r"Pool\s+\w+\s+:\s+Total\s+addresses"
            ]
        },
        {
            "id": "show_ip_nat",
            "command": "show ip nat translations",
            "category": "Layer 3/4 NAT / PAT",
            "description": "Shows inside/outside NAT translation tables and pool statistics.",
            "patterns": [
                r"show\s+ip\s+nat\s+(?:translations|statistics|stat)",
                r"Pro\s+Inside\s+global\s+Inside\s+local\s+Outside\s+local\s+Outside\s+global",
                r"Total\s+active\s+translations"
            ]
        },
        {
            "id": "show_interfaces_status",
            "command": "show interfaces status",
            "category": "Layer 1/2 Switchport Status",
            "description": "Displays switchport operational states (connected, notconnect, err-disabled).",
            "patterns": [
                r"show\s+int(?:erfaces)?\s+status",
                r"Port\s+Name\s+Status\s+Vlan\s+Duplex\s+Speed\s+Type",
                r"(?:Fa|Gi)\d+[\/\d]*\s+.*?\s+(?:connected|notconnect|err-disabled)"
            ]
        },
        {
            "id": "show_ip_ospf",
            "command": "show ip ospf neighbor",
            "category": "Layer 3 Dynamic Routing Adjacency",
            "description": "Checks OSPF neighbor states (FULL/2WAY/INIT/DOWN).",
            "patterns": [
                r"show\s+ip\s+ospf\s+(?:neighbor|interface|database)",
                r"Neighbor\s+ID\s+Pri\s+State\s+Dead\s+Time\s+Address\s+Interface",
                r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\s+\d+\s+(?:FULL|2WAY|INIT|DOWN)"
            ]
        },
        {
            "id": "ping",
            "command": "ping <destination>",
            "category": "Layer 3 Reachability Testing",
            "description": "Verifies end-to-end ICMP echo replies, round-trip time, and packet loss.",
            "patterns": [
                r"ping\s+\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}",
                r"Sending\s+\d+,\s+\d+-byte\s+ICMP\s+Echos",
                r"Success\s+rate\s+is\s+\d+\s+percent",
                r"Reply\s+from\s+\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}:",
                r"Request\s+timed\s+out\."
            ]
        },
        {
            "id": "ipconfig",
            "command": "ipconfig /all",
            "category": "Host IP Configuration",
            "description": "Displays host IP address, subnet mask, default gateway, and DNS servers.",
            "patterns": [
                r"ipconfig(?:\s+\/all)?",
                r"IPv4\s+Address[.\s:]+\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}",
                r"Subnet\s+Mask[.\s:]+\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}",
                r"Default\s+Gateway[.\s:]+\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}"
            ]
        }
    ]

    @classmethod
    def validate(cls, show_outputs: str, symptom: str = "", category: str = "") -> Dict[str, Any]:
        """
        Analyzes the supplied CLI text, matches patterns for known show commands,
        and provides a coverage report with gap analysis.
        """
        clean_cli = str(show_outputs or "").strip()
        lines = clean_cli.splitlines()

        coverages: List[CommandCoverage] = []
        present_count = 0
        missing_count = 0
        present_ids = set()

        for cmd_def in cls.SUPPORTED_COMMANDS:
            cmd_name = cmd_def["command"]
            cmd_cat = cmd_def["category"]
            cmd_desc = cmd_def["description"]
            patterns = cmd_def["patterns"]

            matched = False
            snippet = None

            for pat in patterns:
                for line in lines:
                    m = re.search(pat, line, re.IGNORECASE)
                    if m:
                        matched = True
                        snippet = line.strip()
                        break
                if matched:
                    break

            if matched:
                present_count += 1
                present_ids.add(cmd_def["id"])
                coverages.append(CommandCoverage(
                    command=cmd_name,
                    category=cmd_cat,
                    status="PRESENT",
                    description=cmd_desc,
                    detected_snippet=snippet
                ))
            else:
                missing_count += 1
                coverages.append(CommandCoverage(
                    command=cmd_name,
                    category=cmd_cat,
                    status="MISSING",
                    description=cmd_desc,
                    detected_snippet=None
                ))

        # Check sufficiency: Ping alone is only symptom evidence; requires at least 1 show command or ipconfig
        diagnostic_commands = present_ids - {"ping"}
        is_sufficient = len(clean_cli) >= 15 and len(diagnostic_commands) >= 1

        # Gap analysis calculation
        gaps = []
        cat_upper = category.upper()

        if cat_upper in ("VLAN", "GATEWAY") or "vlan" in symptom.lower() or "gateway" in symptom.lower():
            if "show_ip_int_brief" not in present_ids:
                gaps.append("Missing 'show ip interface brief' to verify sub-interface and router IP status.")
            if "show_interfaces_trunk" not in present_ids:
                gaps.append("Missing 'show interfaces trunk' to verify switch-router trunking encapsulation.")
            if "show_vlan_brief" not in present_ids:
                gaps.append("Missing 'show vlan brief' to verify access port VLAN membership.")

        if cat_upper in ("ROUTING", "GATEWAY") or "route" in symptom.lower() or "ping" in symptom.lower():
            if "show_ip_route" not in present_ids:
                gaps.append("Missing 'show ip route' to verify whether destination prefix exists in routing table.")

        if cat_upper == "ACL" or "acl" in symptom.lower() or "filter" in symptom.lower() or "block" in symptom.lower():
            if "show_access_lists" not in present_ids:
                gaps.append("Missing 'show access-lists' to verify packet filter rules and match counters.")

        if cat_upper == "DHCP" or "dhcp" in symptom.lower() or "apipa" in symptom.lower():
            if "show_ip_dhcp" not in present_ids and "ipconfig" not in present_ids:
                gaps.append("Missing 'show ip dhcp binding' or 'ipconfig /all' to inspect client lease status.")

        if cat_upper == "NAT" or "nat" in symptom.lower() or "pat" in symptom.lower():
            if "show_ip_nat" not in present_ids:
                gaps.append("Missing 'show ip nat translations' to verify active translation entries.")

        if not gaps:
            if present_count == 0:
                gaps.append("No recognized Cisco IOS show commands or host outputs detected in the provided evidence.")
            elif missing_count > 0:
                gaps.append(f"Basic evidence detected ({present_count} commands present). Running additional diagnostic show commands will increase root-cause confidence.")

        return {
            "is_sufficient": is_sufficient,
            "present_count": present_count,
            "missing_count": missing_count,
            "total_supported": len(cls.SUPPORTED_COMMANDS),
            "coverages": [c.to_dict() for c in coverages],
            "gap_analysis": gaps,
            "present_command_ids": list(present_ids)
        }
