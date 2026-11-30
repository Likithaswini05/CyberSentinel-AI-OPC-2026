# CyberSentinel AI – Autonomous Cybersecurity Agent

**Aditya University | Drive Ready – AI Agents One Person Company (OPC) Initiative 2026**  
**Roll Number:** `24P31A12E3`  
**Repository:** `24P31A12E3_DriveReady_OPC_2026`

---

## Project Overview

**CyberSentinel AI** is a modular, multi-agent autonomous cybersecurity system written in Python. It analyzes security logs, detects brute-force attacks, investigates suspicious IP addresses, identifies phishing URLs/emails, detects anomalies using Machine Learning (`scikit-learn`), calculates threat risk scores, recommends mitigations, and generates structured incident reports.

## Multi-Agent Architecture

1. **Log Analysis Agent** – Parses and normalizes raw authentication and system logs.
2. **Threat Intelligence Agent** – Checks IP addresses against threat indicators and reputation feeds.
3. **Phishing Detection Agent** – Evaluates URLs and email content for phishing signals.
4. **Anomaly Detection Agent** – Uses `scikit-learn` (Isolation Forest) to spot unusual behavior.
5. **Risk Assessment Agent** – Aggregates findings and computes a quantitative threat risk score (0–100).
6. **Incident Response Agent** – Recommends security actions and generates structured incident reports.
7. **Main Orchestrator Agent** – Coordinates all 6 specialized agents through a structured JSON message workflow.

## 10-Day Development Roadmap

| Day | Task | Status |
| :--- | :--- | :--- |
| [Day-1](./Day-1/README.md) | Introduction to AI Agents & Cybersecurity Agent Setup | Completed |
| Day-2 | Security Log Analysis Agent | Pending |
| Day-3 | Brute-Force Detection Agent | Pending |
| Day-4 | Suspicious IP Investigation Agent (Threat Intelligence) | Pending |
| Day-5 | Phishing Detection Agent | Pending |
| Day-6 | ML Anomaly Detection Agent (`scikit-learn`) | Pending |
| Day-7 | Risk Assessment Agent | Pending |
| Day-8 | Incident Response Agent | Pending |
| Day-9 | Multi-Agent Orchestrator | Pending |
| Day-10 | Final CyberSentinel AI Integration & End-to-End Testing | Pending |

## Folder Structure

```text
24P31A12E3_DriveReady_OPC_2026/
├── Day-1/
│   ├── task.py
│   └── README.md
├── requirements.txt
└── README.md
```

## Quick Start (Windows PowerShell)

```powershell
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run Day-1
python Day-1/task.py
```
