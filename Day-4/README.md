# Day-4: Suspicious IP Investigation Agent (Threat Intelligence)

## 1. Task Title
**Day-4: Suspicious IP Investigation Agent**

## 2. Objective
- Build `ThreatIntelAgent` to investigate IP addresses flagged by log or brute-force analysis.
- Separate valid, invalid, private/internal, and public IP addresses using Python's `ipaddress` module.
- Check public IPs against a Threat Intelligence IOC database and demonstrate REST API enrichment with `requests`.

## 3. Introduction
Once an attack is detected from an IP address, analysts need context: Is it an internal student laptop (`10.0.0.15`), a well-known DNS server (`8.8.8.8`), or a known Tor exit node / botnet (`185.220.101.4`)? **ThreatIntelAgent** automates this lookup step.

## 4. Technologies Used
- **Python 3.10+**
- **`ipaddress` (Standard Library)**: IPv4/IPv6 validation and private-network detection
- **`requests`**: REST API integration (`--live` mode for `ip-api.com`)
- **JSON (`json`)**: Structured `AgentMessage` reporting

## 5. Implementation Explanation
1. **`perceive()`**: Validates each IP string and determines whether it is private/loopback or public.
2. **`analyze()`**: Skips IOC lookup for private IPs, checks public IPs against `LOCAL_IOC_DATABASE`, optionally queries a REST API (`_fetch_live_geo`) when `--live` is enabled, and assigns `LOW`, `MEDIUM`, or `HIGH` risk.
3. **`act()`**: Emits an `AgentMessage` with `task_type="THREAT_INTEL_REPORT"`.

## 6. Complete Execution Steps (Windows PowerShell)
```powershell
# Offline deterministic mode (default)
python Day-4/task.py

# Optional: Enable live REST API geolocation lookup
python Day-4/task.py --live
```

## 7. Sample Input
5 IP strings (`SAMPLE_IPS`): `["185.220.101.4", "10.0.0.15", "8.8.8.8", "45.155.205.91", "invalid-ip"]`.

## 8. Expected Output
```text
=================================================================
   CyberSentinel AI - Day 4: Suspicious IP Investigation Agent
=================================================================
[INFO] Active Agent : ThreatIntelAgent
[INFO] Live API Mode: False

--- Threat Intelligence Output (AgentMessage) ---
{
  "sender": "ThreatIntelAgent",
  "receiver": "MainOrchestratorAgent",
  "task_type": "THREAT_INTEL_REPORT",
  "payload": {
    "event_id": "INTEL-20261130-01",
    "total_ips_checked": 5,
    "flagged_ips": 2,
    "severity": "HIGH",
    "investigations": [ ... ]
  }
}
```

## 9. Screenshots
> Save a screenshot of your PowerShell terminal output as `Day-4/screenshot_day4.png` and embed it here:
> ```markdown
> ![Day-4 Terminal Output](./screenshot_day4.png)
> ```

## 10. Learning Outcomes
- Validated IP addresses and filtered internal vs. external traffic safely.
- Built a threat intelligence lookup workflow combining local IOC feeds and REST APIs.
- Handled network timeouts gracefully so the agent remains reliable offline.
