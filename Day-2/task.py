"""
CyberSentinel AI - Day 2: Security Log Analysis Agent
Aditya University Drive Ready - AI Agents OPC Initiative 2026
Roll Number: 24P31A12E3

This script implements the LogAnalysisAgent, which parses raw authentication
and system logs using Regular Expressions and Pandas DataFrames, then outputs
structured findings as an AgentMessage.
"""

import importlib.util
from pathlib import Path
import re
from typing import Any, Dict, List
import pandas as pd


def _load_day1_base():
    """Load BaseCyberAgent and AgentMessage from Day-1 without name collision."""
    day1_path = Path(__file__).resolve().parent.parent / "Day-1" / "task.py"
    spec = importlib.util.spec_from_file_location("day1_base", day1_path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module.BaseCyberAgent, module.AgentMessage


BaseCyberAgent, AgentMessage = _load_day1_base()


SAMPLE_LOGS = [
    "2026-11-30 09:10:01 sshd Failed password for invalid user admin from 185.220.101.4 port 54122",
    "2026-11-30 09:10:05 sshd Failed password for invalid user root from 185.220.101.4 port 54129",
    "2026-11-30 09:10:09 sshd Failed password for user admin from 185.220.101.4 port 54135",
    "2026-11-30 09:11:12 sshd Accepted password for user student01 from 10.0.0.15 port 49811",
    "2026-11-30 09:12:30 sshd Failed password for user postgres from 45.155.205.91 port 33210",
    "2026-11-30 09:13:02 web-auth HTTP 401 Unauthorized login attempt for user finance_lead from 203.0.113.77",
    "2026-11-30 09:14:45 sshd Accepted password for user faculty02 from 10.0.0.22 port 51004",
]


class LogAnalysisAgent(BaseCyberAgent):
    """
    Day-2 Agent: Parses raw security log lines into structured records using
    regex and summarizes patterns with Pandas.
    """

    SSH_PATTERN = re.compile(
        r"^(?P<timestamp>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})\s+"
        r"(?P<service>\S+)\s+"
        r"(?P<status>Failed|Accepted)\s+password\s+for\s+(?:invalid\s+user\s+|user\s+)?"
        r"(?P<username>\S+)\s+from\s+(?P<source_ip>\d+\.\d+\.\d+\.\d+)"
    )

    WEB_PATTERN = re.compile(
        r"^(?P<timestamp>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})\s+"
        r"(?P<service>\S+)\s+HTTP\s+(?P<http_code>\d{3})\s+.*?"
        r"for\s+user\s+(?P<username>\S+)\s+from\s+(?P<source_ip>\d+\.\d+\.\d+\.\d+)"
    )

    def __init__(self) -> None:
        super().__init__(
            name="LogAnalysisAgent",
            role="Parse and summarize raw authentication & system logs",
        )

    def _parse_line(self, line: str) -> Dict[str, Any]:
        """Parse a single log entry into a normalized dictionary."""
        ssh_match = self.SSH_PATTERN.search(line)
        if ssh_match:
            data = ssh_match.groupdict()
            outcome = "FAILED" if data["status"] == "Failed" else "SUCCESS"
            return {
                "timestamp": data["timestamp"],
                "service": data["service"],
                "username": data["username"],
                "source_ip": data["source_ip"],
                "outcome": outcome,
                "raw": line,
            }

        web_match = self.WEB_PATTERN.search(line)
        if web_match:
            data = web_match.groupdict()
            outcome = "FAILED" if data["http_code"] in {"401", "403"} else "SUCCESS"
            return {
                "timestamp": data["timestamp"],
                "service": data["service"],
                "username": data["username"],
                "source_ip": data["source_ip"],
                "outcome": outcome,
                "raw": line,
            }

        return {
            "timestamp": "UNKNOWN",
            "service": "unknown",
            "username": "unknown",
            "source_ip": "0.0.0.0",
            "outcome": "UNPARSED",
            "raw": line,
        }

    def perceive(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Step 1: Collect log lines safely and parse them into structured records."""
        safe_data = input_data if isinstance(input_data, dict) else {}
        raw_logs = safe_data.get("logs")
        if not isinstance(raw_logs, list):
            raw_logs = []

        # Only process non-empty string lines; unmatched lines are marked UNPARSED safely
        parsed_records = [
            self._parse_line(line.strip())
            for line in raw_logs
            if isinstance(line, str) and line.strip()
        ]
        event_id = str(safe_data.get("event_id") or "LOG-BATCH-01").strip() or "LOG-BATCH-01"
        return {
            "event_id": event_id,
            "records": parsed_records,
        }

    def analyze(self, perceived_data: Dict[str, Any]) -> Dict[str, Any]:
        """Step 2: Use Pandas to compute security log statistics and top offenders."""
        records = perceived_data["records"]
        df = pd.DataFrame(records)

        if df.empty:
            return {
                "event_id": perceived_data["event_id"],
                "total_logs": 0,
                "failed_count": 0,
                "success_count": 0,
                "top_failed_ips": {},
                "targeted_users": [],
                "severity": "LOW",
                "parsed_records": [],
            }

        failed_df = df[df["outcome"] == "FAILED"]
        success_df = df[df["outcome"] == "SUCCESS"]

        # Convert numpy integer counts to standard Python ints for clean JSON output
        top_failed_ips = {
            str(ip): int(count)
            for ip, count in failed_df["source_ip"].value_counts().items()
        }
        targeted_users = sorted(str(user) for user in failed_df["username"].unique().tolist())

        failed_count = int(len(failed_df))
        severity = "HIGH" if failed_count >= 5 else ("MEDIUM" if failed_count >= 2 else "LOW")

        return {
            "event_id": perceived_data["event_id"],
            "total_logs": int(len(df)),
            "failed_count": failed_count,
            "success_count": int(len(success_df)),
            "top_failed_ips": top_failed_ips,
            "targeted_users": targeted_users,
            "severity": severity,
            "parsed_records": records,
        }

    def act(self, analysis_result: Dict[str, Any]) -> AgentMessage:
        """Step 3: Return structured summary without duplicating raw lines."""
        summary_payload = {k: v for k, v in analysis_result.items() if k != "parsed_records"}
        summary_payload["next_agent"] = "BruteForceDetectionAgent"
        return AgentMessage(
            sender=self.name,
            receiver="MainOrchestratorAgent",
            task_type="LOG_ANALYSIS_REPORT",
            payload=summary_payload,
        )


def main() -> None:
    print("=" * 65)
    print("   CyberSentinel AI - Day 2: Security Log Analysis Agent")
    print("=" * 65)

    agent = LogAnalysisAgent()
    print(f"[INFO] Active Agent: {agent.name} ({agent.role})")
    print(f"[INFO] Ingesting {len(SAMPLE_LOGS)} sample security log lines...\n")

    message = agent.run({"event_id": "LOG-20261130-01", "logs": SAMPLE_LOGS})

    print("--- Log Analysis Output (AgentMessage) ---")
    print(message.to_json())
    print("\n[SUCCESS] Day-2 Security Log Analysis completed!")


if __name__ == "__main__":
    main()
