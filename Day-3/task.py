"""
CyberSentinel AI - Day 3: Brute-Force Detection Agent
Aditya University Drive Ready - AI Agents OPC Initiative 2026
Roll Number: 24P31A12E3

This script implements BruteForceDetectionAgent, which uses a sliding time-window
algorithm to detect rapid failed login bursts and credential-stuffing attacks.
"""

from collections import defaultdict
from datetime import datetime, timedelta
import importlib.util
from pathlib import Path
from typing import Any, Dict, List


def _load_day1_base():
    """Load BaseCyberAgent and AgentMessage from Day-1 without name collision."""
    day1_path = Path(__file__).resolve().parent.parent / "Day-1" / "task.py"
    spec = importlib.util.spec_from_file_location("day1_base", day1_path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module.BaseCyberAgent, module.AgentMessage


BaseCyberAgent, AgentMessage = _load_day1_base()


SAMPLE_EVENTS = [
    {"timestamp": "2026-11-30 10:00:02", "source_ip": "185.220.101.4", "username": "admin", "outcome": "FAILED"},
    {"timestamp": "2026-11-30 10:00:15", "source_ip": "185.220.101.4", "username": "admin", "outcome": "FAILED"},
    {"timestamp": "2026-11-30 10:00:29", "source_ip": "185.220.101.4", "username": "root", "outcome": "FAILED"},
    {"timestamp": "2026-11-30 10:00:44", "source_ip": "185.220.101.4", "username": "ubuntu", "outcome": "FAILED"},
    {"timestamp": "2026-11-30 10:01:05", "source_ip": "185.220.101.4", "username": "admin", "outcome": "FAILED"},
    {"timestamp": "2026-11-30 10:01:20", "source_ip": "10.0.0.15", "username": "student01", "outcome": "FAILED"},
    {"timestamp": "2026-11-30 10:01:35", "source_ip": "10.0.0.15", "username": "student01", "outcome": "SUCCESS"},
    {"timestamp": "2026-11-30 10:02:00", "source_ip": "91.240.118.172", "username": "user1", "outcome": "FAILED"},
    {"timestamp": "2026-11-30 10:09:30", "source_ip": "91.240.118.172", "username": "user1", "outcome": "FAILED"},
]


class BruteForceDetectionAgent(BaseCyberAgent):
    """
    Day-3 Agent: Detects brute-force and credential-stuffing patterns using
    a sliding time-window over failed authentication events.
    """

    def __init__(self, threshold: int = 5, window_minutes: int = 5) -> None:
        super().__init__(
            name="BruteForceDetectionAgent",
            role="Sliding-Window Brute-Force & Credential-Stuffing Detector",
        )
        self.threshold = threshold
        self.window = timedelta(minutes=window_minutes)

    def perceive(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Step 1: Filter failed authentication events safely and parse timestamps."""
        safe_data = input_data if isinstance(input_data, dict) else {}
        events = safe_data.get("events")
        if not isinstance(events, list):
            events = []

        failed_by_ip: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

        for event in events:
            if not isinstance(event, dict):
                continue
            if str(event.get("outcome", "")).upper() != "FAILED":
                continue

            raw_ts = event.get("timestamp")
            source_ip = str(event.get("source_ip") or "").strip()
            if not raw_ts or not source_ip:
                continue

            try:
                ts = datetime.strptime(str(raw_ts).strip(), "%Y-%m-%d %H:%M:%S")
            except ValueError:
                # Skip malformed timestamp entries safely without crashing
                continue

            failed_by_ip[source_ip].append(
                {
                    "dt": ts,
                    "timestamp": str(raw_ts).strip(),
                    "username": str(event.get("username") or "unknown").strip() or "unknown",
                }
            )

        # Sort each IP's failures chronologically before applying the sliding window
        for ip in failed_by_ip:
            failed_by_ip[ip].sort(key=lambda item: item["dt"])

        event_id = str(safe_data.get("event_id") or "BF-BATCH-01").strip() or "BF-BATCH-01"
        return {
            "event_id": event_id,
            "failed_by_ip": dict(failed_by_ip),
        }

    def analyze(self, perceived_data: Dict[str, Any]) -> Dict[str, Any]:
        """Step 2: Apply two-pointer sliding window per IP to detect rapid failure bursts."""
        alerts = []

        for ip, attempts in perceived_data["failed_by_ip"].items():
            left = 0
            max_burst = 0
            burst_start = None
            burst_end = None
            best_window_attempts: List[Dict[str, Any]] = []

            # Two-pointer sliding window: expand right, shrink left when span exceeds self.window
            for right in range(len(attempts)):
                while attempts[right]["dt"] - attempts[left]["dt"] > self.window:
                    left += 1
                window_count = right - left + 1
                if window_count > max_burst:
                    max_burst = window_count
                    burst_start = attempts[left]["timestamp"]
                    burst_end = attempts[right]["timestamp"]
                    best_window_attempts = attempts[left : right + 1]

            if max_burst >= self.threshold:
                unique_users = sorted({item["username"] for item in best_window_attempts})
                attack_type = (
                    "CREDENTIAL_STUFFING / SPRAYING"
                    if len(unique_users) >= 3
                    else "PASSWORD_BRUTE_FORCE"
                )
                alerts.append(
                    {
                        "source_ip": ip,
                        "attack_type": attack_type,
                        "max_attempts_in_window": max_burst,
                        "window_start": burst_start,
                        "window_end": burst_end,
                        "targeted_usernames": unique_users,
                        "recommended_action": f"Temporarily block {ip} and escalate to ThreatIntelAgent.",
                    }
                )

        severity = "HIGH" if alerts else "LOW"
        return {
            "event_id": perceived_data["event_id"],
            "threshold_attempts": self.threshold,
            "window_minutes": int(self.window.total_seconds() // 60),
            "ips_analyzed": len(perceived_data["failed_by_ip"]),
            "brute_force_detected": bool(alerts),
            "severity": severity,
            "alerts": alerts,
        }

    def act(self, analysis_result: Dict[str, Any]) -> AgentMessage:
        """Step 3: Emit a structured Brute-Force Alert message."""
        return AgentMessage(
            sender=self.name,
            receiver="MainOrchestratorAgent",
            task_type="BRUTE_FORCE_ALERT",
            payload=analysis_result,
        )


def main() -> None:
    print("=" * 65)
    print("   CyberSentinel AI - Day 3: Brute-Force Detection Agent")
    print("=" * 65)

    agent = BruteForceDetectionAgent(threshold=5, window_minutes=5)
    window_mins = int(agent.window.total_seconds() // 60)
    print(f"[INFO] Active Agent : {agent.name}")
    print(f"[INFO] Rule         : >= {agent.threshold} failed logins within {window_mins} minutes\n")

    message = agent.run({"event_id": "BF-20261130-01", "events": SAMPLE_EVENTS})

    print("--- Brute-Force Detection Output (AgentMessage) ---")
    print(message.to_json())
    print("\n[SUCCESS] Day-3 Brute-Force Detection completed!")


if __name__ == "__main__":
    main()
