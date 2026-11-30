# Day-1: Introduction to AI Agents & Cybersecurity Agent Setup

## 1. Task Title
**Day-1: Introduction to AI Agents and Cybersecurity Agent Setup**

## 2. Objective
- Understand what an **AI Agent** is and how it differs from a regular script (Perceive → Analyze → Act loop with memory and structured messaging).
- Set up the **CyberSentinel AI** project structure following the mandatory `24P31A12E3_DriveReady_OPC_2026` repository convention.
- Build a foundational object-oriented cybersecurity agent (`CyberSentinelSetupAgent`) capable of verifying the Python environment and performing initial security event triage.

## 3. Introduction
Traditional programs execute fixed instructions from top to bottom. In contrast, an **AI Agent** observes its environment (**Perceive**), reasons about the data (**Analyze**), takes a decision or produces an output (**Act**), and stores context (**Memory**).

In **CyberSentinel AI**, we will build 7 specialized agents over 10 days. Today (Day-1), we establish the shared blueprint (`BaseCyberAgent`) and a standard JSON communication envelope (`AgentMessage`) so every future agent (Log Analysis, Brute-Force Detection, Phishing Detection, ML Anomaly Detection, Risk Assessment, Incident Response, and Orchestrator) can talk to each other cleanly.

## 4. Technologies Used
- **Python 3.10+** (tested on Python 3.11)
- **Object-Oriented Programming (OOP)**: Abstract Base Classes (`abc`), inheritance, and `@dataclass`
- **JSON (`json`)**: Structured inter-agent messaging
- **Standard Library**: `datetime`, `uuid`, `platform`, `sys`, `typing`

## 5. Implementation Explanation
The code in [`task.py`](./task.py) contains three key components:

1. **`AgentMessage` (Dataclass)**
   - Represents a standardized message passed between agents.
   - Fields: `sender`, `receiver`, `task_type`, `payload`, `message_id`, and `timestamp`.
   - Includes `to_json()` to serialize the message into readable JSON.

2. **`BaseCyberAgent` (Abstract Base Class)**
   - Defines the mandatory workflow for every CyberSentinel AI agent:
     - `perceive(input_data)`: Cleans and normalizes incoming raw data.
     - `analyze(perceived_data)`: Evaluates risk or detects patterns.
     - `act(analysis_result)`: Emits a structured `AgentMessage`.
     - `run(input_data)`: Executes all three steps in sequence and records a summary in `self.memory`.

3. **`CyberSentinelSetupAgent` (Concrete Day-1 Agent)**
   - Inherits from `BaseCyberAgent`.
   - Verifies the local Python and OS environment via `check_environment()`.
   - Evaluates sample security events (`FAILED_LOGIN_BURST`, `NORMAL_LOGIN`) and assigns a `HIGH`, `MEDIUM`, or `LOW` severity with a recommended action.

## 6. Complete Execution Steps (Windows PowerShell)

1. Open **VS Code** and open your project folder `24P31A12E3_DriveReady_OPC_2026`.
2. Open the integrated terminal (**PowerShell**) using `` Ctrl + ` ``.
3. Install the project dependencies (needed for upcoming days):
   ```powershell
   pip install -r requirements.txt
   ```
4. Run the Day-1 script:
   ```powershell
   python Day-1/task.py
   ```
   *(Or navigate into `Day-1` and run `python task.py`)*

## 7. Sample Input
The script processes two built-in sample security event dictionaries:

```json
{
  "event_id": "EVT-101",
  "event_type": "FAILED_LOGIN_BURST",
  "source_ip": "192.168.1.45",
  "username": "admin",
  "attempts": 8
}
```

```json
{
  "event_id": "EVT-102",
  "event_type": "NORMAL_LOGIN",
  "source_ip": "10.0.0.12",
  "username": "student01",
  "attempts": 1
}
```

## 8. Expected Output

```text
=================================================================
   CyberSentinel AI - Autonomous Cybersecurity Agent (Day 1)
=================================================================
[INFO] Initialized Agent : CyberSentinel-SetupAgent
[INFO] Agent Role        : Environment Verification & Initial Security Triage

--- Environment Check ---
  python_version      : 3.11.9
  operating_system    : Windows 10
  executable          : C:\...\python.exe
  agent_status        : READY

--- Running Autonomous Triage Loop ---

[INPUT EVENT] {"event_id": "EVT-101", "event_type": "FAILED_LOGIN_BURST", "source_ip": "192.168.1.45", "username": "admin", "attempts": 8}
[AGENT OUTPUT MESSAGE]
{
  "sender": "CyberSentinel-SetupAgent",
  "receiver": "MainOrchestratorAgent",
  "task_type": "INITIAL_TRIAGE_REPORT",
  "payload": {
    "event_id": "EVT-101",
    "event_type": "FAILED_LOGIN_BURST",
    "source_ip": "192.168.1.45",
    "username": "admin",
    "attempts": 8,
    "severity": "HIGH",
    "recommended_action": "Escalate to Brute-Force / Threat Intel Agent and monitor IP."
  },
  "message_id": "a1b2c3d4",
  "timestamp": "2026-11-30 04:25:00 UTC"
}

[INPUT EVENT] {"event_id": "EVT-102", "event_type": "NORMAL_LOGIN", "source_ip": "10.0.0.12", "username": "student01", "attempts": 1}
[AGENT OUTPUT MESSAGE]
{
  "sender": "CyberSentinel-SetupAgent",
  "receiver": "MainOrchestratorAgent",
  "task_type": "INITIAL_TRIAGE_REPORT",
  "payload": {
    "event_id": "EVT-102",
    "event_type": "NORMAL_LOGIN",
    "source_ip": "10.0.0.12",
    "username": "student01",
    "attempts": 1,
    "severity": "LOW",
    "recommended_action": "Record event in audit logs; no immediate action required."
  },
  "message_id": "e5f6g7h8",
  "timestamp": "2026-11-30 04:25:00 UTC"
}

--- Agent Memory Summary ---
Total events processed: 2
[
  {
    "timestamp": "2026-11-30 04:25:00 UTC",
    "event_id": "EVT-101",
    "severity": "HIGH"
  },
  {
    "timestamp": "2026-11-30 04:25:00 UTC",
    "event_id": "EVT-102",
    "severity": "LOW"
  }
]

[SUCCESS] Day-1 Cybersecurity Agent setup completed!
```

## 9. Screenshots
> Add a screenshot of your PowerShell terminal output inside VS Code after running `python Day-1/task.py`.
>
> Example markdown once you save `screenshot_day1.png` inside `Day-1/`:
> ```markdown
> ![Day-1 Terminal Output](./screenshot_day1.png)
> ```

## 10. Learning Outcomes
- Understood the **Perceive → Analyze → Act** autonomous AI agent loop.
- Built a reusable `BaseCyberAgent` abstract base class in Python.
- Implemented a standardized JSON `AgentMessage` format for multi-agent communication.
- Verified the local Windows/VS Code Python environment and initialized the official OPC 2026 GitHub structure.
