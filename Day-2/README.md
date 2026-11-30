# Day-2: Security Log Analysis Agent

## 1. Task Title
**Day-2: Security Log Analysis Agent**

## 2. Objective
- Build `LogAnalysisAgent` on top of Day-1's `BaseCyberAgent` architecture.
- Parse raw SSH and Web authentication logs using **Regular Expressions (`re`)**.
- Aggregate failed/successful logins, top offending IP addresses, and targeted usernames using **Pandas (`pandas`)**.

## 3. Introduction
Security Operations Centers (SOCs) receive thousands of unstructured text log lines every minute. Before any threat detection can happen, logs must be parsed into clean, structured fields (`timestamp`, `service`, `username`, `source_ip`, `outcome`). Today's **LogAnalysisAgent** converts raw text logs into structured records and computes actionable statistics.

## 4. Technologies Used
- **Python 3.10+**
- **Pandas (`pandas`)**: DataFrame aggregation and frequency counts
- **Regular Expressions (`re`)**: Pattern matching for SSH and HTTP authentication logs
- **JSON (`json`)**: Structured `AgentMessage` reporting

## 5. Implementation Explanation
1. **Reusing Day-1 Base Architecture**: `_load_day1_base()` loads `BaseCyberAgent` and `AgentMessage` from `Day-1/task.py`.
2. **`perceive()`**: Applies `SSH_PATTERN` and `WEB_PATTERN` regex rules to extract `timestamp`, `service`, `username`, `source_ip`, and `outcome` (`FAILED` / `SUCCESS`).
3. **`analyze()`**: Loads parsed records into a `pandas.DataFrame`, filters failed logins, counts top offending IPs (`value_counts()`), lists targeted usernames, and assigns `LOW`, `MEDIUM`, or `HIGH` severity.
4. **`act()`**: Packages the summary into an `AgentMessage` with `task_type="LOG_ANALYSIS_REPORT"` ready for `BruteForceDetectionAgent`.

## 6. Complete Execution Steps (Windows PowerShell)
```powershell
# Ensure dependencies are installed
pip install -r requirements.txt

# Run Day-2 from the project root
python Day-2/task.py
```

## 7. Sample Input
7 sample SSH and Web authentication log lines embedded in `SAMPLE_LOGS`, including repeated failed SSH attempts from `185.220.101.4` and normal logins from `10.0.0.15` and `10.0.0.22`.

## 8. Expected Output
```text
=================================================================
   CyberSentinel AI - Day 2: Security Log Analysis Agent
=================================================================
[INFO] Active Agent: LogAnalysisAgent (Parse and summarize raw authentication & system logs)
[INFO] Ingesting 7 sample security log lines...

--- Log Analysis Output (AgentMessage) ---
{
  "sender": "LogAnalysisAgent",
  "receiver": "MainOrchestratorAgent",
  "task_type": "LOG_ANALYSIS_REPORT",
  "payload": {
    "event_id": "LOG-20261130-01",
    "total_logs": 7,
    "failed_count": 5,
    "success_count": 2,
    "top_failed_ips": {
      "185.220.101.4": 3,
      "45.155.205.91": 1,
      "203.0.113.77": 1
    },
    "targeted_users": [
      "admin",
      "finance_lead",
      "postgres",
      "root"
    ],
    "severity": "HIGH",
    "next_agent": "BruteForceDetectionAgent"
  },
  "message_id": "...",
  "timestamp": "..."
}
```

## 9. Screenshots
> Save a screenshot of your PowerShell terminal output as `Day-2/screenshot_day2.png` and embed it here:
> ```markdown
> ![Day-2 Terminal Output](./screenshot_day2.png)
> ```

## 10. Learning Outcomes
- Parsed unstructured cybersecurity logs using Python regular expressions.
- Used `pandas.DataFrame` to group, filter, and summarize security events.
- Connected a new specialized agent to the Day-1 `AgentMessage` workflow.
