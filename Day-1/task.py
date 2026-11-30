"""
CyberSentinel AI - Day 1: Introduction to AI Agents and Cybersecurity Agent Setup
Aditya University Drive Ready - AI Agents OPC Initiative 2026
Roll Number: 24P31A12E3

This script introduces core AI Agent concepts using Object-Oriented Programming (OOP):
1. Structured Agent Communication (AgentMessage)
2. Base Agent Blueprint (BaseCyberAgent with Perceive -> Analyze -> Act lifecycle)
3. First Working Cybersecurity Agent (CyberSentinelSetupAgent)
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
import json
import platform
import sys
import uuid
from typing import Any, Dict, List


@dataclass
class AgentMessage:
    """
    Standard message format used by CyberSentinel AI agents to communicate.
    All specialized agents in future days will exchange data using this structure.
    """

    sender: str
    receiver: str
    task_type: str
    payload: Dict[str, Any]
    # Auto-generate a short unique ID and UTC timestamp for every message
    message_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    )

    def to_json(self) -> str:
        """Convert the message into a formatted JSON string safely."""
        # default=str ensures non-standard objects never crash JSON serialization
        return json.dumps(asdict(self), indent=2, default=str)


class BaseCyberAgent(ABC):
    """
    Abstract base class for all CyberSentinel AI agents.
    Every AI agent follows the Perceive -> Analyze -> Act autonomous loop.
    """

    def __init__(self, name: str, role: str) -> None:
        self.name = name
        self.role = role
        # Memory stores a short audit log of every event processed by this agent
        self.memory: List[Dict[str, Any]] = []

    @abstractmethod
    def perceive(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Step 1: Receive and validate raw environment data or events."""

    @abstractmethod
    def analyze(self, perceived_data: Dict[str, Any]) -> Dict[str, Any]:
        """Step 2: Reason over the perceived data to detect risks or patterns."""

    @abstractmethod
    def act(self, analysis_result: Dict[str, Any]) -> AgentMessage:
        """Step 3: Take an action or produce a structured response message."""

    def run(self, input_data: Dict[str, Any]) -> AgentMessage:
        """Execute the full Perceive -> Analyze -> Act agent cycle."""
        # Safely coerce invalid/non-dict input so subclasses never crash on None
        safe_input = input_data if isinstance(input_data, dict) else {}

        # 1. Perceive: read and clean raw event data
        perceived = self.perceive(safe_input)
        # 2. Analyze: evaluate threat level and decide next action
        analysis = self.analyze(perceived)
        # 3. Act: package the result into a structured AgentMessage
        response = self.act(analysis)

        # Save a concise summary in agent memory for tracking
        self.memory.append(
            {
                "timestamp": response.timestamp,
                "event_id": perceived.get("event_id"),
                "severity": analysis.get("severity"),
            }
        )
        return response


class CyberSentinelSetupAgent(BaseCyberAgent):
    """
    Day-1 Agent: Verifies the runtime environment and performs an initial
    rule-based triage on an incoming security event.
    """

    HIGH_RISK_EVENTS = {"FAILED_LOGIN_BURST", "MALWARE_ALERT", "UNAUTHORIZED_ACCESS"}
    MEDIUM_RISK_EVENTS = {"PORT_SCAN", "UNKNOWN_IP_LOGIN"}

    def __init__(self) -> None:
        super().__init__(
            name="CyberSentinel-SetupAgent",
            role="Environment Verification & Initial Security Triage",
        )

    @staticmethod
    def _clean_text(value: Any, default: str) -> str:
        """Return a trimmed string, falling back to default if missing or empty."""
        if value is None:
            return default
        text = str(value).strip()
        return text if text else default

    @staticmethod
    def _clean_attempts(value: Any) -> int:
        """Safely convert attempts into a non-negative integer."""
        try:
            return max(0, int(value))
        except (TypeError, ValueError):
            return 0

    def check_environment(self) -> Dict[str, str]:
        """Collect basic system readiness details for CyberSentinel AI."""
        return {
            "python_version": platform.python_version(),
            "operating_system": f"{platform.system()} {platform.release()}",
            "executable": sys.executable,
            "agent_status": "READY",
        }

    def perceive(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract and safely normalize fields from a raw security event."""
        safe_data = input_data if isinstance(input_data, dict) else {}
        return {
            "event_id": self._clean_text(safe_data.get("event_id"), "EVT-000"),
            "event_type": self._clean_text(safe_data.get("event_type"), "UNKNOWN").upper(),
            "source_ip": self._clean_text(safe_data.get("source_ip"), "0.0.0.0"),
            "username": self._clean_text(safe_data.get("username"), "unknown"),
            "attempts": self._clean_attempts(safe_data.get("attempts")),
        }

    def analyze(self, perceived_data: Dict[str, Any]) -> Dict[str, Any]:
        """Determine threat severity and recommended next agent."""
        event_type = perceived_data.get("event_type", "UNKNOWN")
        attempts = self._clean_attempts(perceived_data.get("attempts"))

        # Classify severity using known risky event types and login attempt thresholds
        if event_type in self.HIGH_RISK_EVENTS or attempts >= 5:
            severity = "HIGH"
            recommended_action = "Escalate to Brute-Force / Threat Intel Agent and monitor IP."
        elif event_type in self.MEDIUM_RISK_EVENTS or attempts >= 3:
            severity = "MEDIUM"
            recommended_action = "Log event and inspect source IP reputation."
        else:
            severity = "LOW"
            recommended_action = "Record event in audit logs; no immediate action required."

        return {
            "event_id": perceived_data.get("event_id", "EVT-000"),
            "event_type": event_type,
            "source_ip": perceived_data.get("source_ip", "0.0.0.0"),
            "username": perceived_data.get("username", "unknown"),
            "attempts": attempts,
            "severity": severity,
            "recommended_action": recommended_action,
        }

    def act(self, analysis_result: Dict[str, Any]) -> AgentMessage:
        """Package the triage decision into a structured AgentMessage."""
        return AgentMessage(
            sender=self.name,
            receiver="MainOrchestratorAgent",
            task_type="INITIAL_TRIAGE_REPORT",
            payload=analysis_result,
        )


def main() -> None:
    print("=" * 65)
    print("   CyberSentinel AI - Autonomous Cybersecurity Agent (Day 1)")
    print("=" * 65)

    # 1. Initialize the Day-1 Agent
    agent = CyberSentinelSetupAgent()
    print(f"[INFO] Initialized Agent : {agent.name}")
    print(f"[INFO] Agent Role        : {agent.role}")

    # 2. Check environment readiness
    env_info = agent.check_environment()
    print("\n--- Environment Check ---")
    for key, value in env_info.items():
        print(f"  {key:<20}: {value}")

    # 3. Sample security events to demonstrate the Perceive -> Analyze -> Act loop
    sample_events = [
        {
            "event_id": "EVT-101",
            "event_type": "FAILED_LOGIN_BURST",
            "source_ip": "192.168.1.45",
            "username": "admin",
            "attempts": 8,
        },
        {
            "event_id": "EVT-102",
            "event_type": "NORMAL_LOGIN",
            "source_ip": "10.0.0.12",
            "username": "student01",
            "attempts": 1,
        },
    ]

    print("\n--- Running Autonomous Triage Loop ---")
    for event in sample_events:
        print(f"\n[INPUT EVENT] {json.dumps(event)}")
        result_message = agent.run(event)
        print("[AGENT OUTPUT MESSAGE]")
        print(result_message.to_json())

    print("\n--- Agent Memory Summary ---")
    print(f"Total events processed: {len(agent.memory)}")
    print(json.dumps(agent.memory, indent=2))
    print("\n[SUCCESS] Day-1 Cybersecurity Agent setup completed!")


if __name__ == "__main__":
    main()
