# Day-6: ML Anomaly Detection Agent

## 1. Task Title
**Day-6: ML Anomaly Detection Agent**

## 2. Objective
- Build `AnomalyDetectionAgent` using **Scikit-learn (`IsolationForest` + `StandardScaler`)** and **Pandas**.
- Train an unsupervised Machine Learning model on normal user session behavior.
- Detect unusual sessions (e.g., 3 AM login + massive data transfer + port scanning) and explain the deviations.

## 3. Introduction
Static rules catch known attacks, but zero-day threats or insider data exfiltration often look subtly different from normal activity. **Isolation Forest** is an unsupervised anomaly detection algorithm that isolates rare, unusual data points without needing labeled attack examples.

## 4. Technologies Used
- **Python 3.10+**
- **Scikit-learn (`scikit-learn`)**: `Pipeline`, `StandardScaler`, `IsolationForest`
- **Pandas (`pandas`)**: Tabular feature engineering
- **JSON (`json`)**: Structured `AgentMessage` reporting

## 5. Implementation Explanation
1. **`_train_baseline()`**: Fits a `StandardScaler` + `IsolationForest` pipeline on 10 normal daytime sessions (`failed_attempts`, `login_hour`, `bytes_transferred_kb`, `unique_ports`).
2. **`perceive()`**: Converts incoming session telemetry into a `pandas.DataFrame`.
3. **`analyze()`**: Predicts `NORMAL` (`1`) or `ANOMALY` (`-1`), records the model's `decision_score`, and explains which features deviated from normal averages.
4. **`act()`**: Emits an `AgentMessage` with `task_type="ANOMALY_DETECTION_REPORT"`.

## 6. Complete Execution Steps (Windows PowerShell)
```powershell
python Day-6/task.py
```

## 7. Sample Input
Two incoming sessions (`NEW_SESSIONS`):
- `SES-201` (`student01`): 0 failed attempts, 11:00 AM, 460 KB, 2 ports.
- `SES-202` (`backup_svc`): 14 failed attempts, 3:00 AM, 85,000 KB, 48 ports.

## 8. Expected Output
```text
=================================================================
   CyberSentinel AI - Day 6: ML Anomaly Detection Agent
=================================================================
[INFO] Active Agent : AnomalyDetectionAgent
[INFO] ML Pipeline  : StandardScaler -> IsolationForest (trained on normal baseline)

--- ML Anomaly Detection Output (AgentMessage) ---
{
  "sender": "AnomalyDetectionAgent",
  "receiver": "MainOrchestratorAgent",
  "task_type": "ANOMALY_DETECTION_REPORT",
  "payload": {
    "event_id": "ML-20261130-01",
    "model": "StandardScaler + IsolationForest",
    "sessions_evaluated": 2,
    "anomalies_detected": 1,
    "severity": "HIGH",
    "predictions": [
      {
        "session_id": "SES-201",
        "username": "student01",
        "status": "NORMAL",
        "decision_score": ...,
        "deviations": []
      },
      {
        "session_id": "SES-202",
        "username": "backup_svc",
        "status": "ANOMALY",
        "decision_score": ...,
        "deviations": [
          "High failed_attempts (14 vs avg 0.3)",
          "Off-hours login_hour (3:00)",
          "Data spike (85000 KB vs avg 476 KB)",
          "Unusual port fan-out (48 ports)"
        ]
      }
    ]
  }
}
```

## 9. Screenshots
> Save a screenshot of your PowerShell terminal output as `Day-6/screenshot_day6.png` and embed it here:
> ```markdown
> ![Day-6 Terminal Output](./screenshot_day6.png)
> ```

## 10. Learning Outcomes
- Built an unsupervised ML anomaly detector with `scikit-learn`.
- Standardized numerical security telemetry features using `StandardScaler` in a `Pipeline`.
- Added human-readable explanations alongside ML predictions for SOC analysts.
