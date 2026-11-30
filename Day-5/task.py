"""
CyberSentinel AI - Day 5: Phishing Detection Agent
Aditya University Drive Ready - AI Agents OPC Initiative 2026
Roll Number: 24P31A12E3

This script implements PhishingDetectionAgent, which inspects URLs and email
content for phishing indicators (typosquatting, suspicious TLDs, IP URLs,
urgent social-engineering keywords) and supports optional LLM review.
"""

import importlib.util
import os
from pathlib import Path
import re
from typing import Any, Dict, List
from urllib.parse import urlparse


def _load_day1_base():
    """Load BaseCyberAgent and AgentMessage from Day-1 without name collision."""
    day1_path = Path(__file__).resolve().parent.parent / "Day-1" / "task.py"
    spec = importlib.util.spec_from_file_location("day1_base", day1_path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module.BaseCyberAgent, module.AgentMessage


BaseCyberAgent, AgentMessage = _load_day1_base()


SAMPLE_ITEMS = [
    {
        "item_id": "MSG-01",
        "url": "http://paypa1-secure-login.xyz/verify-account?session=991",
        "sender_email": "security-alert@paypa1-support.xyz",
        "subject": "URGENT: Your account is suspended! Verify password immediately",
        "body": "Click the link within 2 hours to confirm your OTP and avoid permanent lock.",
    },
    {
        "item_id": "MSG-02",
        "url": "https://portal.adityauniversity.in/student/dashboard",
        "sender_email": "academics@adityauniversity.in",
        "subject": "Drive Ready OPC 2026 Schedule Update",
        "body": "Please review your weekly project submission timeline on the student portal.",
    },
]


class PhishingDetectionAgent(BaseCyberAgent):
    """
    Day-5 Agent: Scores URLs and email text for phishing risk using heuristic
    rules and an optional LLM hook if OPENAI_API_KEY is configured.
    """

    SUSPICIOUS_TLDS = {".xyz", ".top", ".tk", ".click", ".gq", ".ml"}
    URGENT_KEYWORDS = {
        "urgent",
        "suspended",
        "verify immediately",
        "confirm your otp",
        "password",
        "wire transfer",
        "permanent lock",
    }
    TYPOSQUAT_PATTERNS = ("paypa1", "g00gle", "micros0ft", "amaz0n", "hdfc-verify", "sbi-kyc")

    def __init__(self) -> None:
        super().__init__(
            name="PhishingDetectionAgent",
            role="URL & Email Phishing Classifier",
        )

    def _score_url(self, url: str) -> Dict[str, Any]:
        """Inspect URL structure for common phishing signals."""
        score = 0
        reasons: List[str] = []
        parsed = urlparse(url.lower())
        host = parsed.netloc

        if parsed.scheme == "http":
            score += 20
            reasons.append("Uses unencrypted HTTP instead of HTTPS")
        if "@" in url:
            score += 25
            reasons.append("Contains '@' symbol used for URL obfuscation")
        if re.match(r"^\d{1,3}(\.\d{1,3}){3}$", host.split(":")[0]):
            score += 30
            reasons.append("Uses raw IP address instead of a domain name")
        if any(host.endswith(tld) for tld in self.SUSPICIOUS_TLDS):
            score += 25
            reasons.append("Uses high-risk top-level domain (TLD)")
        if any(pattern in host for pattern in self.TYPOSQUAT_PATTERNS):
            score += 35
            reasons.append("Potential brand typosquatting detected in domain")
        if len(url) > 75 or host.count(".") >= 3:
            score += 10
            reasons.append("Unusually long URL or excessive subdomains")

        return {"url_score": score, "url_reasons": reasons, "domain": host}

    def _score_email(self, subject: str, body: str) -> Dict[str, Any]:
        """Inspect email subject and body for social-engineering urgency cues."""
        text = f"{subject} {body}".lower()
        matched = [kw for kw in self.URGENT_KEYWORDS if kw in text]
        score = min(len(matched) * 15, 45)
        reasons = [f"Urgency/credential keyword found: '{kw}'" for kw in matched]
        return {"email_score": score, "email_reasons": reasons}

    def _optional_llm_note(self) -> str:
        """Demonstrate optional LLM integration hook without failing offline."""
        if os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY"):
            return "LLM API key detected (ready for semantic phishing explanation)."
        return "Heuristic-only mode (set OPENAI_API_KEY or GEMINI_API_KEY for optional LLM review)."

    def perceive(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Step 1: Normalize incoming URL and email payload."""
        items = input_data.get("items", [])
        return {
            "event_id": input_data.get("event_id", "PHISH-BATCH-01"),
            "items": items,
        }

    def analyze(self, perceived_data: Dict[str, Any]) -> Dict[str, Any]:
        """Step 2: Combine URL and email scores into a phishing verdict."""
        results = []
        phishing_hits = 0

        for item in perceived_data["items"]:
            url_res = self._score_url(item.get("url", ""))
            email_res = self._score_email(item.get("subject", ""), item.get("body", ""))
            total_score = min(url_res["url_score"] + email_res["email_score"], 100)
            reasons = url_res["url_reasons"] + email_res["email_reasons"]

            if total_score >= 60:
                verdict = "PHISHING"
                phishing_hits += 1
            elif total_score >= 30:
                verdict = "SUSPICIOUS"
            else:
                verdict = "LEGITIMATE"

            results.append(
                {
                    "item_id": item.get("item_id"),
                    "domain": url_res["domain"],
                    "risk_score": total_score,
                    "verdict": verdict,
                    "indicators": reasons,
                }
            )

        severity = "HIGH" if phishing_hits > 0 else "LOW"
        return {
            "event_id": perceived_data["event_id"],
            "items_scanned": len(results),
            "phishing_detected": phishing_hits,
            "severity": severity,
            "llm_status": self._optional_llm_note(),
            "results": results,
        }

    def act(self, analysis_result: Dict[str, Any]) -> AgentMessage:
        """Step 3: Package phishing classification results into an AgentMessage."""
        return AgentMessage(
            sender=self.name,
            receiver="MainOrchestratorAgent",
            task_type="PHISHING_ANALYSIS_REPORT",
            payload=analysis_result,
        )


def main() -> None:
    print("=" * 65)
    print("   CyberSentinel AI - Day 5: Phishing Detection Agent")
    print("=" * 65)

    agent = PhishingDetectionAgent()
    print(f"[INFO] Active Agent: {agent.name} ({agent.role})\n")

    message = agent.run({"event_id": "PHISH-20261130-01", "items": SAMPLE_ITEMS})

    print("--- Phishing Detection Output (AgentMessage) ---")
    print(message.to_json())
    print("\n[SUCCESS] Day-5 Phishing Detection completed!")


if __name__ == "__main__":
    main()
