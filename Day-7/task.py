"""
CyberSentinel AI - Day 7: Risk Assessment Agent
Aditya University Drive Ready - AI Agents OPC Initiative 2026
Roll Number: 24P31A12E3

This script implements RiskAssessmentAgent, which aggregates findings from
upstream cybersecurity agents (Log Analysis, Brute-Force, Threat Intel,
Phishing, and ML Anomaly Detection) to compute a weighted threat risk score
(0-100) and overall severity level.
"""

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


# Sample combined findings matching outputs produced by Days 2-6 agents
SAMPLE_SCENARIOS: List[Dict[str, Any]] = [
    {
        "event_id": "RISK-20261202-01",
        "target": "auth-gateway / backup_svc",
        "signals": {
            "log_analysis": {"failed_count": 5, "severity": "HIGH"},
            "brute_force": {"brute_force_detected": True, "alerts_count": 1, "severity": "HIGH"},
            "threat_intel": {"flagged_ips": 2, "highest_confidence": 95, "severity": "HIGH"},
            "phishing": {"phishing_detected": 1, "max_risk_score": 100, "severity": "HIGH"},
            "anomaly_detection": {"anomalies_detected": 1, "min_decision_score": -0.0719, "severity": "HIGH"},
        },
    },
    {
        "event_id": "RISK-20261202-02",
        "target": "student-portal / student01",
        "signals": {
            "log_analysis": {"failed_count": 1, "severity": "LOW"},
            "brute_force": {"brute_force_detected": False, "alerts_count": 0, "severity": "LOW"},
            "threat_intel": {"flagged_ips": 0, "highest_confidence": 20, "severity": "LOW"},
            "phishing": {"phishing_detected": 0, "max_risk_score": 0, "severity": "LOW"},
            "anomaly_detection": {"anomalies_detected": 0, "min_decision_score": 0.1151, "severity": "LOW"},
        },
    },
]


class RiskAssessmentAgent(BaseCyberAgent):
    """
    Day-7 Agent: Combines multi-agent security signals into a quantitative
    0-100 risk score, severity tier, and prioritized risk drivers.
    """

    # Maximum weight contributed by each detection domain (total = 100)
    DOMAIN_WEIGHTS: Dict[str, int] = {
        "log_analysis": 15,
        "brute_force": 25,
        "threat_intel": 20,
        "phishing": 20,
        "anomaly_detection": 20,
    }

    SEVERITY_MULTIPLIER: Dict[str, float] = {
        "CRITICAL": 1.0,
        "HIGH": 0.9,
        "MEDIUM": 0.55,
        "LOW": 0.1,
    }

    def __init__(self) -> None:
        super().__init__(
            name="RiskAssessmentAgent",
            role="Multi-Signal Threat Risk Scoring & Severity Evaluator",
        )

    @staticmethod
    def _safe_int(value: Any, default: int = 0) -> int:
        """Convert value to non-negative int safely."""
        try:
            return max(0, int(value))
        except (TypeError, ValueError):
            return default

    def _score_domain(self, domain: str, report: Any) -> Dict[str, Any]:
        """Compute normalized risk contribution for a single agent domain."""
        max_weight = self.DOMAIN_WEIGHTS[domain]
        if not isinstance(report, dict):
            return {"domain": domain, "points": 0.0, "max_points": max_weight, "driver": None}

        sev = str(report.get("severity", "LOW")).upper()
        base_ratio = self.SEVERITY_MULTIPLIER.get(sev, 0.1)
        driver = None

        if domain == "log_analysis":
            failed = self._safe_int(report.get("failed_count"))
            ratio = min(1.0, failed / 5.0) if failed > 0 else 0.0
            ratio = max(ratio, base_ratio if failed > 0 else 0.0)
            if failed >= 2:
                driver = f"{failed} failed login events recorded in logs"

        elif domain == "brute_force":
            detected = bool(report.get("brute_force_detected"))
            alerts = self._safe_int(report.get("alerts_count"))
            ratio = 1.0 if detected else (base_ratio if alerts > 0 else 0.0)
            if detected:
                driver = f"Active brute-force burst detected ({max(1, alerts)} IP alert)"

        elif domain == "threat_intel":
            flagged = self._safe_int(report.get("flagged_ips"))
            conf = min(100, self._safe_int(report.get("highest_confidence")))
            ratio = (conf / 100.0) if flagged > 0 else 0.0
            if flagged > 0:
                driver = f"{flagged} malicious/suspicious public IP(s) matched IOC feed (confidence {conf}%)"

        elif domain == "phishing":
            phishing_hits = self._safe_int(report.get("phishing_detected"))
            phish_score = min(100, self._safe_int(report.get("max_risk_score")))
            ratio = (phish_score / 100.0) if (phishing_hits > 0 or phish_score >= 30) else 0.0
            if phishing_hits > 0:
                driver = f"Phishing link/email detected (score {phish_score}/100)"
            elif phish_score >= 30:
                driver = f"Suspicious URL/email detected (score {phish_score}/100)"

        elif domain == "anomaly_detection":
            anomalies = self._safe_int(report.get("anomalies_detected"))
            ratio = 1.0 if anomalies > 0 else 0.0
            if anomalies > 0:
                driver = f"ML IsolationForest flagged {anomalies} anomalous session(s)"

        else:
            ratio = 0.0

        points = round(max_weight * ratio, 2)
        return {"domain": domain, "points": points, "max_points": max_weight, "driver": driver}

    @staticmethod
    def _classify_risk(score: int) -> Dict[str, str]:
        """Map numeric 0-100 risk score to severity tier and escalation priority."""
        if score >= 80:
            return {
                "risk_level": "CRITICAL",
                "recommended_action": "Trigger immediate Incident Response containment and block attacker IPs.",
            }
        if score >= 60:
            return {
                "risk_level": "HIGH",
                "recommended_action": "Escalate to IncidentResponseAgent for urgent investigation and mitigation.",
            }
        if score >= 30:
            return {
                "risk_level": "MEDIUM",
                "recommended_action": "Monitor source IP and notify SOC analyst for review.",
            }
        return {
            "risk_level": "LOW",
            "recommended_action": "No immediate escalation needed; retain telemetry in audit logs.",
        }

    def perceive(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Step 1: Validate incoming multi-agent signal dictionary safely."""
        safe_data = input_data if isinstance(input_data, dict) else {}
        signals = safe_data.get("signals")
        if not isinstance(signals, dict):
            signals = {}

        event_id = str(safe_data.get("event_id") or "RISK-BATCH-01").strip() or "RISK-BATCH-01"
        target = str(safe_data.get("target") or "unknown-asset").strip() or "unknown-asset"
        return {
            "event_id": event_id,
            "target": target,
            "signals": signals,
        }

    def analyze(self, perceived_data: Dict[str, Any]) -> Dict[str, Any]:
        """Step 2: Calculate weighted 0-100 risk score and collect top drivers."""
        signals = perceived_data["signals"]
        breakdown: Dict[str, Dict[str, Any]] = {}
        drivers: List[str] = []
        total_points = 0.0

        for domain in self.DOMAIN_WEIGHTS:
            res = self._score_domain(domain, signals.get(domain))
            breakdown[domain] = {
                "score": res["points"],
                "max_score": res["max_points"],
            }
            total_points += res["points"]
            if res["driver"]:
                drivers.append(res["driver"])

        risk_score = min(100, round(total_points))
        classification = self._classify_risk(risk_score)

        return {
            "event_id": perceived_data["event_id"],
            "target": perceived_data["target"],
            "risk_score": risk_score,
            "severity": classification["risk_level"],
            "domain_breakdown": breakdown,
            "top_risk_drivers": drivers,
            "recommended_action": classification["recommended_action"],
            "next_agent": "IncidentResponseAgent",
        }

    def act(self, analysis_result: Dict[str, Any]) -> AgentMessage:
        """Step 3: Package risk assessment summary into a structured AgentMessage."""
        return AgentMessage(
            sender=self.name,
            receiver="MainOrchestratorAgent",
            task_type="RISK_ASSESSMENT_REPORT",
            payload=analysis_result,
        )


def main() -> None:
    print("=" * 65)
    print("   CyberSentinel AI - Day 7: Risk Assessment Agent")
    print("=" * 65)

    agent = RiskAssessmentAgent()
    print(f"[INFO] Active Agent : {agent.name}")
    print(f"[INFO] Role         : {agent.role}\n")

    for scenario in SAMPLE_SCENARIOS:
        print(f"--- Evaluating Scenario: {scenario['event_id']} ({scenario['target']}) ---")
        message = agent.run(scenario)
        print(message.to_json())
        print()

    print("[SUCCESS] Day-7 Risk Assessment completed!")


if __name__ == "__main__":
    main()
