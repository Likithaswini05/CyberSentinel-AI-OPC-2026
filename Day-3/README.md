# Day-3: Brute-Force Detection Agent

## 1. Task Title
**Day-3: Brute-Force Detection Agent**

## 2. Objective
- Implement `BruteForceDetectionAgent` using a **sliding time-window algorithm**.
- Distinguish normal occasional login typos from rapid brute-force bursts (`>= 5` failures in 5 minutes).
- Classify attacks into `PASSWORD_BRUTE_FORCE` or `CREDENTIAL_STUFFING / SPRAYING`.

## 3. Introduction
A single failed login is usually a forgotten password. However, many failed attempts from the same IP address within a few minutes indicates an automated **brute-force** or **credential-stuffing** attack. By using a sliding time window, the agent avoids false alarms from events spread hours apart while catching rapid bursts immediately.

## 4. Technologies Used
- **Python 3.10+**
- **Sliding Window Algorithm** (`datetime`, `timedelta`, two-pointer window)
- **Collections (`defaultdict`)** for grouping authentication attempts by IP
- **JSON (`json`)** via `AgentMessage`

## 5. Implementation Explanation
1. **`perceive()`**: Filters only `FAILED` events, parses timestamps into `datetime` objects, groups them by `source_ip`, and sorts chronologically.
2. **`analyze()`**: Uses a two-pointer sliding window (`left`, `right`) of 5 minutes for each IP. If the maximum number of failures in any 5-minute window reaches `threshold` (5), it raises an alert and checks how many distinct usernames were targeted.
3. **`act()`**: Returns an `AgentMessage` with `task_type="BRUTE_FORCE_ALERT"`.

## 6. Complete Execution Steps (Windows PowerShell)
```powershell
python Day-3/task.py
```

## 7. Sample Input
9 chronological login events (`SAMPLE_EVENTS` in `task.py`), including:
- `185.220.101.4`: 5 failed attempts across `admin`, `root`, and `ubuntu` within 63 seconds.
- `10.0.0.15`: 1 failed attempt followed by 1 successful login.
- `91.240.118.172`: 2 failed attempts separated by 7.5 minutes (outside the 5-minute burst threshold).

## 8. Expected Output
```text
=================================================================
   CyberSentinel AI - Day 3: Brute-Force Detection Agent
=================================================================
[INFO] Active Agent : BruteForceDetectionAgent
[INFO] Rule         : >= 5 failed logins within 5 minutes

--- Brute-Force Detection Output (AgentMessage) ---
{
  "sender": "BruteForceDetectionAgent",
  "receiver": "MainOrchestratorAgent",
  "task_type": "BRUTE_FORCE_ALERT",
  "payload": {
    "event_id": "BF-20261130-01",
    "threshold_attempts": 5,
    "window_minutes": 5,
    "ips_analyzed": 3,
    "brute_force_detected": true,
    "severity": "HIGH",
    "alerts": [
      {
        "source_ip": "185.220.101.4",
        "attack_type": "CREDENTIAL_STUFFING / SPRAYING",
        "max_attempts_in_window": 5,
        "window_start": "2026-11-30 10:00:02",
        "window_end": "2026-11-30 10:01:05",
        "targeted_usernames": [
          "admin",
          "root",
          "ubuntu"
        ],
        "recommended_action": "Temporarily block 185.220.101.4 and escalate to ThreatIntelAgent."
      }
    ]
  },
  "message_id": "...",
  "timestamp": "..."
}
```

## 9. Screenshots
> Save a screenshot of your PowerShell terminal output as `Day-3/screenshot_day3.png` and embed it here:
> ```markdown
> ![Day-3 Terminal Output](./screenshot_day3.png)
> ```

## 10. Learning Outcomes
- Implemented a two-pointer sliding time-window detector in Python.
- Differentiated single-target brute force from multi-user credential stuffing.
- Reduced false positives by ignoring spaced-out failed logins.
