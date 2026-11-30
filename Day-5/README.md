# Day-5: Phishing Detection Agent

## 1. Task Title
**Day-5: Phishing Detection Agent**

## 2. Objective
- Build `PhishingDetectionAgent` to detect malicious URLs and social-engineering emails.
- Inspect URL structure (HTTPS vs HTTP, raw IP hosts, suspicious TLDs, typosquatting) and email urgency keywords.
- Compute a 0–100 phishing risk score and classify items as `LEGITIMATE`, `SUSPICIOUS`, or `PHISHING`.

## 3. Introduction
Phishing remains the #1 initial attack vector in cybersecurity. Attackers use fake look-alike domains (e.g., `paypa1-secure-login.xyz`) and urgent language ("account suspended", "verify immediately") to steal credentials. **PhishingDetectionAgent** automatically inspects URLs and messages before users click them.

## 4. Technologies Used
- **Python 3.10+**
- **`urllib.parse` & `re`**: URL decomposition and pattern matching
- **`os` (Optional LLM Hook)**: Checks for `OPENAI_API_KEY` or `GEMINI_API_KEY`
- **JSON (`json`)**: Structured `AgentMessage` reporting

## 5. Implementation Explanation
1. **`_score_url()`**: Parses the URL and adds risk points for `http://`, `@` obfuscation, raw IP hosts, risky TLDs (`.xyz`, `.tk`, etc.), and brand typosquatting.
2. **`_score_email()`**: Scans subject and body text for coercive/urgent phishing triggers.
3. **`analyze()`**: Combines both scores (capped at 100) and labels each message `PHISHING` (`>= 60`), `SUSPICIOUS` (`>= 30`), or `LEGITIMATE` (`< 30`).
4. **`act()`**: Returns an `AgentMessage` with `task_type="PHISHING_ANALYSIS_REPORT"`.

## 6. Complete Execution Steps (Windows PowerShell)
```powershell
python Day-5/task.py
```

## 7. Sample Input
Two messages (`SAMPLE_ITEMS`):
- `MSG-01`: `http://paypa1-secure-login.xyz/verify-account?session=991` with urgent suspension text.
- `MSG-02`: `https://portal.adityauniversity.in/student/dashboard` with a normal academic announcement.

## 8. Expected Output
```text
=================================================================
   CyberSentinel AI - Day 5: Phishing Detection Agent
=================================================================
[INFO] Active Agent: PhishingDetectionAgent (URL & Email Phishing Classifier)

--- Phishing Detection Output (AgentMessage) ---
{
  "sender": "PhishingDetectionAgent",
  "receiver": "MainOrchestratorAgent",
  "task_type": "PHISHING_ANALYSIS_REPORT",
  "payload": {
    "event_id": "PHISH-20261130-01",
    "items_scanned": 2,
    "phishing_detected": 1,
    "severity": "HIGH",
    "results": [
      {
        "item_id": "MSG-01",
        "domain": "paypa1-secure-login.xyz",
        "risk_score": 100,
        "verdict": "PHISHING",
        "indicators": [ ... ]
      },
      {
        "item_id": "MSG-02",
        "domain": "portal.adityauniversity.in",
        "risk_score": 0,
        "verdict": "LEGITIMATE",
        "indicators": []
      }
    ]
  }
}
```

## 9. Screenshots
> Save a screenshot of your PowerShell terminal output as `Day-5/screenshot_day5.png` and embed it here:
> ```markdown
> ![Day-5 Terminal Output](./screenshot_day5.png)
> ```

## 10. Learning Outcomes
- Parsed URLs safely with `urllib.parse` to extract hosts and schemes.
- Combined heuristic URL scoring and NLP keyword matching to catch phishing.
- Built a clean optional hook for future LLM-based semantic verification.
