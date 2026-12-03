# Day-7: Risk Assessment Agent

## 1. Task Title
**Day-7: Risk Assessment Agent**

## 2. Objective
- Build `RiskAssessmentAgent` on top of Day-1's `BaseCyberAgent` architecture.
- Aggregate findings from all upstream detection agents (Log Analysis, Brute-Force, Threat Intelligence, Phishing, and ML Anomaly Detection).
- Compute a normalized **0–100 threat risk score**, assign a severity level (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`), and explain the top risk drivers.

## 3. Introduction
Individual security alerts often look noisy on their own. A single failed login might be harmless, whereas a failed-login burst **plus** a malicious Tor IP **plus** a 3 AM ML anomaly represents a critical incident. **RiskAssessmentAgent** acts as the central scoring engine that weighs evidence across all specialized agents so responders know what to handle first.

## 4. Technologies Used
- **Python 3.10+**
- **Object-Oriented Programming (`BaseCyberAgent`, `AgentMessage`)** reused from Day-1
- **Weighted Multi-Factor Risk Scoring** (`DOMAIN_WEIGHTS` summing to `100`)
- **JSON (`json`)** structured reporting

## 5. Implementation Explanation
1. **Domain Weights (`100` points total)**:
   - `log_analysis` (`15` pts)
   - `brute_force` (`25` pts)
   - `threat_intel` (`20` pts)
   - `phishing` (`20` pts)
   - `anomaly_detection` (`20` pts)
2. **`perceive()`**: Safely validates the incoming scenario dictionary and extracts multi-agent `signals`.
3. **`analyze()`**: Computes each domain's weighted score, sums them into `risk_score` (`0–100`), maps the score to `LOW` (`< 30`), `MEDIUM` (`30–59`), `HIGH` (`60–79`), or `CRITICAL` (`>= 80`), and lists human-readable `top_risk_drivers`.
4. **`act()`**: Emits an `AgentMessage` with `task_type="RISK_ASSESSMENT_REPORT"` targeting `IncidentResponseAgent` next.

## 6. Complete Execution Steps (Windows PowerShell)
```powershell
python Day-7/task.py
```
*(Or `.\.venv\Scripts\python.exe Day-7/task.py` if using the project virtual environment.)*

## 7. Sample Input
Two multi-agent telemetry scenarios (`SAMPLE_SCENARIOS`):
- `RISK-20261202-01` (`auth-gateway / backup_svc`): High failed logins, brute-force burst, malicious IOC IP (`95%` confidence), phishing hit (`100/100`), and ML anomaly.
- `RISK-20261202-02` (`student-portal / student01`): Normal baseline activity across all 5 detection agents.

## 8. Expected Output
```text
=================================================================
   CyberSentinel AI - Day 7: Risk Assessment Agent
=================================================================
[INFO] Active Agent : RiskAssessmentAgent
[INFO] Role         : Multi-Signal Threat Risk Scoring & Severity Evaluator

--- Evaluating Scenario: RISK-20261202-01 (auth-gateway / backup_svc) ---
{
  "sender": "RiskAssessmentAgent",
  "receiver": "MainOrchestratorAgent",
  "task_type": "RISK_ASSESSMENT_REPORT",
  "payload": {
    "event_id": "RISK-20261202-01",
    "target": "auth-gateway / backup_svc",
    "risk_score": 99,
    "severity": "CRITICAL",
    "domain_breakdown": {
      "log_analysis": { "score": 15.0, "max_score": 15 },
      "brute_force": { "score": 25.0, "max_score": 25 },
      "threat_intel": { "score": 19.0, "max_score": 20 },
      "phishing": { "score": 20.0, "max_score": 20 },
      "anomaly_detection": { "score": 20.0, "max_score": 20 }
    },
    "top_risk_drivers": [ ... ],
    "recommended_action": "Trigger immediate Incident Response containment and block attacker IPs.",
    "next_agent": "IncidentResponseAgent"
  }
}

--- Evaluating Scenario: RISK-20261202-02 (student-portal / student01) ---
{
  "sender": "RiskAssessmentAgent",
  "receiver": "MainOrchestratorAgent",
  "task_type": "RISK_ASSESSMENT_REPORT",
  "payload": {
    "event_id": "RISK-20261202-02",
    "target": "student-portal / student01",
    "risk_score": 3,
    "severity": "LOW",
    "top_risk_drivers": [],
    "next_agent": "IncidentResponseAgent"
  }
}
```

## 9. Screenshots
> Save a screenshot of your PowerShell terminal output as `Day-7/screenshot_day7.png` and embed it here:
> ```markdown
> ![Day-7 Terminal Output](./screenshot_day7.png)
> ```

## 10. Learning Outcomes
- Combined outputs from multiple heterogeneous cybersecurity agents into a single risk score.
- Designed transparent, explainable risk scoring (`domain_breakdown` + `top_risk_drivers`).
- Prepared prioritized incident context for Day-8's `IncidentResponseAgent`.
