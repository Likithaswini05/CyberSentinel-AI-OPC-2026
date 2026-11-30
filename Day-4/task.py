"""
CyberSentinel AI - Day 4: Suspicious IP Investigation Agent (Threat Intelligence)
Aditya University Drive Ready - AI Agents OPC Initiative 2026
Roll Number: 24P31A12E3

This script implements ThreatIntelAgent, which validates IP addresses, checks a
local Indicators of Compromise (IOC) feed, and supports optional REST API enrichment.
"""

import argparse
import importlib.util
import ipaddress
from pathlib import Path
from typing import Any, Dict, List
import requests


def _load_day1_base():
    """Load BaseCyberAgent and AgentMessage from Day-1 without name collision."""
    day1_path = Path(__file__).resolve().parent.parent / "Day-1" / "task.py"
    spec = importlib.util.spec_from_file_location("day1_base", day1_path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module.BaseCyberAgent, module.AgentMessage


BaseCyberAgent, AgentMessage = _load_day1_base()


# Simulated local Threat Intelligence IOC database (for offline / deterministic use)
LOCAL_IOC_DATABASE: Dict[str, Dict[str, Any]] = {
    "185.220.101.4": {
        "reputation": "MALICIOUS",
        "category": "Tor Exit Node / Brute-Force Botnet",
        "confidence": 95,
        "country": "DE",
    },
    "45.155.205.91": {
        "reputation": "SUSPICIOUS",
        "category": "Known SSH Scanner",
        "confidence": 78,
        "country": "RU",
    },
    "91.240.118.172": {
        "reputation": "MALICIOUS",
        "category": "Credential Stuffing Infrastructure",
        "confidence": 89,
        "country": "NL",
    },
}

SAMPLE_IPS = ["185.220.101.4", "10.0.0.15", "8.8.8.8", "45.155.205.91", "invalid-ip"]


class ThreatIntelAgent(BaseCyberAgent):
    """
    Day-4 Agent: Investigates IP addresses using IP classification, local IOC
    threat feeds, and optional REST API enrichment.
    """

    def __init__(self, use_live_api: bool = False, timeout_sec: int = 3) -> None:
        super().__init__(
            name="ThreatIntelAgent",
            role="IP Reputation & Threat Intelligence Investigator",
        )
        self.use_live_api = use_live_api
        self.timeout_sec = timeout_sec

    def _fetch_live_geo(self, ip_str: str) -> Dict[str, Any]:
        """Query a public read-only IP geolocation REST API if live mode is enabled."""
        if not self.use_live_api:
            return {"source": "offline-mode"}
        try:
            resp = requests.get(
                f"http://ip-api.com/json/{ip_str}?fields=status,country,isp,org,proxy,hosting",
                timeout=self.timeout_sec,
            )
            if resp.status_code == 200:
                data = resp.json()
                if data.get("status") == "success":
                    return {
                        "source": "ip-api.com",
                        "country": data.get("country"),
                        "isp": data.get("isp"),
                        "proxy_or_vpn": data.get("proxy", False),
                        "hosting_datacenter": data.get("hosting", False),
                    }
                return {"source": "api-unavailable", "message": data.get("message", "lookup failed")}
            return {"source": "api-unavailable", "status_code": resp.status_code}
        except (requests.RequestException, ValueError) as exc:
            return {"source": "api-fallback", "error": str(exc)}

    def perceive(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Step 1: Validate IPv4/IPv6 format and distinguish private, loopback, public, and invalid IPs."""
        safe_data = input_data if isinstance(input_data, dict) else {}
        raw_ips = safe_data.get("ips")
        if not isinstance(raw_ips, list):
            raw_ips = []

        validated = []
        for raw_ip in raw_ips:
            ip_str = "" if raw_ip is None else str(raw_ip).strip()
            try:
                ip_obj = ipaddress.ip_address(ip_str)
                validated.append(
                    {
                        "ip": ip_str,
                        "valid": True,
                        "is_private": ip_obj.is_private or ip_obj.is_loopback,
                        "is_loopback": ip_obj.is_loopback,
                        "version": f"IPv{ip_obj.version}",
                    }
                )
            except ValueError:
                validated.append(
                    {
                        "ip": ip_str or "<empty>",
                        "valid": False,
                        "is_private": False,
                        "is_loopback": False,
                        "version": "N/A",
                    }
                )

        event_id = str(safe_data.get("event_id") or "INTEL-BATCH-01").strip() or "INTEL-BATCH-01"
        return {
            "event_id": event_id,
            "ip_records": validated,
        }

    def analyze(self, perceived_data: Dict[str, Any]) -> Dict[str, Any]:
        """Step 2: Cross-check public IPs with IOC feeds and optional REST enrichment."""
        findings: List[Dict[str, Any]] = []
        flagged_count = 0
        high_risk_found = False

        for rec in perceived_data["ip_records"]:
            ip_str = rec["ip"]
            if not rec["valid"]:
                findings.append({"ip": ip_str, "status": "INVALID_IP", "risk_level": "LOW"})
                continue

            if rec["is_private"]:
                scope = "LOOPBACK" if rec.get("is_loopback") else "INTERNAL_PRIVATE"
                findings.append(
                    {
                        "ip": ip_str,
                        "version": rec["version"],
                        "scope": scope,
                        "reputation": "TRUSTED_INTERNAL",
                        "risk_level": "LOW",
                        "details": "Internal/loopback address; excluded from external IOC lookup.",
                    }
                )
                continue

            ioc = LOCAL_IOC_DATABASE.get(ip_str)
            live_info = self._fetch_live_geo(ip_str)

            if ioc:
                flagged_count += 1
                risk_level = "HIGH" if ioc["reputation"] == "MALICIOUS" else "MEDIUM"
                if risk_level == "HIGH":
                    high_risk_found = True
                findings.append(
                    {
                        "ip": ip_str,
                        "version": rec["version"],
                        "scope": "PUBLIC",
                        "reputation": ioc["reputation"],
                        "category": ioc["category"],
                        "confidence": ioc["confidence"],
                        "country": ioc["country"],
                        "risk_level": risk_level,
                        "enrichment": live_info,
                    }
                )
            else:
                findings.append(
                    {
                        "ip": ip_str,
                        "version": rec["version"],
                        "scope": "PUBLIC",
                        "reputation": "CLEAN_OR_UNKNOWN",
                        "category": "No known IOC match",
                        "confidence": 20,
                        "risk_level": "LOW",
                        "enrichment": live_info,
                    }
                )

        if high_risk_found:
            overall_severity = "HIGH"
        elif flagged_count > 0:
            overall_severity = "MEDIUM"
        else:
            overall_severity = "LOW"

        return {
            "event_id": perceived_data["event_id"],
            "total_ips_checked": len(findings),
            "flagged_ips": flagged_count,
            "severity": overall_severity,
            "investigations": findings,
        }

    def act(self, analysis_result: Dict[str, Any]) -> AgentMessage:
        """Step 3: Return Threat Intelligence Investigation report."""
        return AgentMessage(
            sender=self.name,
            receiver="MainOrchestratorAgent",
            task_type="THREAT_INTEL_REPORT",
            payload=analysis_result,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Day-4 Threat Intelligence Agent")
    parser.add_argument("--live", action="store_true", help="Enable live REST API IP lookup")
    args = parser.parse_args()

    print("=" * 65)
    print("   CyberSentinel AI - Day 4: Suspicious IP Investigation Agent")
    print("=" * 65)

    agent = ThreatIntelAgent(use_live_api=args.live)
    print(f"[INFO] Active Agent : {agent.name}")
    print(f"[INFO] Live API Mode: {args.live}\n")

    message = agent.run({"event_id": "INTEL-20261130-01", "ips": SAMPLE_IPS})

    print("--- Threat Intelligence Output (AgentMessage) ---")
    print(message.to_json())
    print("\n[SUCCESS] Day-4 IP Investigation completed!")


if __name__ == "__main__":
    main()
