"""
CyberSentinel AI - Day 6: ML Anomaly Detection Agent
Aditya University Drive Ready - AI Agents OPC Initiative 2026
Roll Number: 24P31A12E3

This script implements AnomalyDetectionAgent using scikit-learn's IsolationForest
and StandardScaler to detect unusual user/network activity compared to a normal
baseline dataset.
"""

import importlib.util
from pathlib import Path
from typing import Any, Dict, List
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def _load_day1_base():
    """Load BaseCyberAgent and AgentMessage from Day-1 without name collision."""
    day1_path = Path(__file__).resolve().parent.parent / "Day-1" / "task.py"
    spec = importlib.util.spec_from_file_location("day1_base", day1_path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module.BaseCyberAgent, module.AgentMessage


BaseCyberAgent, AgentMessage = _load_day1_base()


FEATURE_COLUMNS = [
    "failed_attempts",
    "login_hour",
    "bytes_transferred_kb",
    "unique_ports",
]

# Normal baseline user activity (typical daytime sessions)
NORMAL_BASELINE_DATA = [
    {"failed_attempts": 0, "login_hour": 9, "bytes_transferred_kb": 420, "unique_ports": 2},
    {"failed_attempts": 1, "login_hour": 10, "bytes_transferred_kb": 510, "unique_ports": 3},
    {"failed_attempts": 0, "login_hour": 11, "bytes_transferred_kb": 380, "unique_ports": 2},
    {"failed_attempts": 0, "login_hour": 14, "bytes_transferred_kb": 600, "unique_ports": 3},
    {"failed_attempts": 1, "login_hour": 15, "bytes_transferred_kb": 490, "unique_ports": 2},
    {"failed_attempts": 0, "login_hour": 16, "bytes_transferred_kb": 450, "unique_ports": 2},
    {"failed_attempts": 0, "login_hour": 10, "bytes_transferred_kb": 530, "unique_ports": 3},
    {"failed_attempts": 1, "login_hour": 13, "bytes_transferred_kb": 470, "unique_ports": 2},
    {"failed_attempts": 0, "login_hour": 11, "bytes_transferred_kb": 410, "unique_ports": 2},
    {"failed_attempts": 0, "login_hour": 12, "bytes_transferred_kb": 495, "unique_ports": 3},
]

# New incoming sessions to evaluate
NEW_SESSIONS = [
    {
        "session_id": "SES-201",
        "username": "student01",
        "failed_attempts": 0,
        "login_hour": 11,
        "bytes_transferred_kb": 460,
        "unique_ports": 2,
    },
    {
        "session_id": "SES-202",
        "username": "backup_svc",
        "failed_attempts": 14,
        "login_hour": 3,
        "bytes_transferred_kb": 85000,
        "unique_ports": 48,
    },
]


class AnomalyDetectionAgent(BaseCyberAgent):
    """
    Day-6 Agent: Uses Machine Learning (Isolation Forest) to detect behavioral
    anomalies that static rules might miss (e.g., 3 AM massive data exfiltration).
    """

    def __init__(self, contamination: float = 0.05) -> None:
        super().__init__(
            name="AnomalyDetectionAgent",
            role="ML Behavioral Anomaly Detector (Isolation Forest)",
        )
        self.pipeline = Pipeline(
            [
                ("scaler", StandardScaler()),
                ("model", IsolationForest(contamination=contamination, random_state=42)),
            ]
        )
        self.baseline_means: Dict[str, float] = {}
        self._train_baseline()

    def _train_baseline(self) -> None:
        """Train the Isolation Forest pipeline on normal baseline behavior."""
        baseline_df = pd.DataFrame(NORMAL_BASELINE_DATA)[FEATURE_COLUMNS]
        self.baseline_means = baseline_df.mean().to_dict()
        self.pipeline.fit(baseline_df)

    def _explain_deviation(self, row: pd.Series) -> List[str]:
        """Identify which features deviated strongly from normal averages."""
        reasons = []
        if row["failed_attempts"] >= 5:
            reasons.append(f"High failed_attempts ({int(row['failed_attempts'])} vs avg {self.baseline_means['failed_attempts']:.1f})")
        if row["login_hour"] < 6 or row["login_hour"] > 22:
            reasons.append(f"Off-hours login_hour ({int(row['login_hour'])}:00)")
        if row["bytes_transferred_kb"] > self.baseline_means["bytes_transferred_kb"] * 5:
            reasons.append(f"Data spike ({int(row['bytes_transferred_kb'])} KB vs avg {self.baseline_means['bytes_transferred_kb']:.0f} KB)")
        if row["unique_ports"] > self.baseline_means["unique_ports"] * 3:
            reasons.append(f"Unusual port fan-out ({int(row['unique_ports'])} ports)")
        return reasons

    def perceive(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Step 1: Convert incoming session records safely into a Pandas DataFrame."""
        safe_data = input_data if isinstance(input_data, dict) else {}
        raw_sessions = safe_data.get("sessions")
        if not isinstance(raw_sessions, list):
            raw_sessions = []

        valid_sessions = [item for item in raw_sessions if isinstance(item, dict)]
        df = pd.DataFrame(valid_sessions)
        event_id = str(safe_data.get("event_id") or "ML-BATCH-01").strip() or "ML-BATCH-01"
        return {
            "event_id": event_id,
            "df": df,
        }

    def analyze(self, perceived_data: Dict[str, Any]) -> Dict[str, Any]:
        """Step 2: Predict normal (1) vs anomaly (-1) and compute anomaly scores."""
        df: pd.DataFrame = perceived_data["df"].copy()
        if df.empty:
            return {
                "event_id": perceived_data["event_id"],
                "model": "StandardScaler + IsolationForest",
                "sessions_evaluated": 0,
                "anomalies_detected": 0,
                "severity": "LOW",
                "predictions": [],
            }

        df = df.reset_index(drop=True)
        # Ensure all required ML feature columns exist and are numeric
        for col in FEATURE_COLUMNS:
            if col not in df.columns:
                df[col] = 0
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

        features = df[FEATURE_COLUMNS]
        preds = self.pipeline.predict(features)
        scores = self.pipeline.decision_function(features)

        predictions = []
        anomaly_count = 0
        for idx, row in df.iterrows():
            is_anomaly = bool(preds[idx] == -1)
            if is_anomaly:
                anomaly_count += 1
            session_id = str(row.get("session_id") or f"SES-{idx + 1:03d}")
            username = str(row.get("username") or "unknown")
            predictions.append(
                {
                    "session_id": session_id,
                    "username": username,
                    "status": "ANOMALY" if is_anomaly else "NORMAL",
                    "decision_score": round(float(scores[idx]), 4),
                    "deviations": self._explain_deviation(row) if is_anomaly else [],
                }
            )

        severity = "HIGH" if anomaly_count > 0 else "LOW"
        return {
            "event_id": perceived_data["event_id"],
            "model": "StandardScaler + IsolationForest",
            "sessions_evaluated": len(predictions),
            "anomalies_detected": anomaly_count,
            "severity": severity,
            "predictions": predictions,
        }

    def act(self, analysis_result: Dict[str, Any]) -> AgentMessage:
        """Step 3: Emit ML anomaly detection report as an AgentMessage."""
        return AgentMessage(
            sender=self.name,
            receiver="MainOrchestratorAgent",
            task_type="ANOMALY_DETECTION_REPORT",
            payload=analysis_result,
        )


def main() -> None:
    print("=" * 65)
    print("   CyberSentinel AI - Day 6: ML Anomaly Detection Agent")
    print("=" * 65)

    agent = AnomalyDetectionAgent()
    print(f"[INFO] Active Agent : {agent.name}")
    print("[INFO] ML Pipeline  : StandardScaler -> IsolationForest (trained on normal baseline)\n")

    message = agent.run({"event_id": "ML-20261130-01", "sessions": NEW_SESSIONS})

    print("--- ML Anomaly Detection Output (AgentMessage) ---")
    print(message.to_json())
    print("\n[SUCCESS] Day-6 ML Anomaly Detection completed!")


if __name__ == "__main__":
    main()
