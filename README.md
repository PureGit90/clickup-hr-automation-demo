# ClickUp HR Operations Automation — Car Wash Multi-Site

Demo for a multi-site car wash company structuring HR operations in ClickUp on top of Google Drive as source of truth. Streamlit app that simulates one core workflow pattern shared across their ~34 documented HR workflows: intake form → ClickUp task → Drive folder provisioning → notification.

## What It Does

1. HR or a site manager submits an intake record (onboarding, change request, or compliance doc renewal)
2. The submission is validated against required fields for that request type — incomplete records are flagged, not silently dropped
3. Claude reads the submission and generates a task checklist plus any compliance flags
4. The submission is mapped to a simulated ClickUp task: list, status, custom fields, assignee, due date
5. A Google Drive folder is provisioned for the employee, with subfolders for Onboarding Docs, Compliance, and ID Verification — including a simulated retry path if a folder name would collide
6. A notification step fires to the assigned manager
7. Every step is recorded in an activity log so the error-handling path is visible, not just the happy path

## How to Run

```bash
# Install dependencies
pip install -r requirements.txt

# Optional: set your Anthropic API key for live checklist generation
export ANTHROPIC_API_KEY=sk-ant-...

# Run the app
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser.

## Environment Variables

| Variable | Required | Description |
|----------|----------|--------------|
| `ANTHROPIC_API_KEY` | No | Anthropic API key for live Claude checklist generation. Without it, the app runs fully in demo mode with realistic canned output. |

## Sandboxed Data Only

This demo uses only the dummy records in `sample_data/sample_submissions.json`. It does not connect to a live ClickUp workspace, Google Drive account, or payroll/HRIS system — by design, mirroring the access-control approach requested for this engagement (least-privilege, sandbox-first, no standing access to live HR records).

## Project Structure

```
.
├── app.py                          # Streamlit app (main entry point)
├── clickup_automation.py           # Validation, task mapping, Drive simulation, AI checklist
├── requirements.txt                # Python dependencies
├── workflow.md                     # Mermaid architecture diagram
├── sample_data/
│   └── sample_submissions.json     # 6 sample intake records across 3 sites
└── README.md
```

## Model

Uses `claude-haiku-4-5-20251001` for the checklist/compliance-flag generation step — fast and cost-efficient for structured summarization on a small payload per submission.

## Production Architecture

```
ClickUp Form → ClickUp Automation/Webhook → Make/Zapier → Google Drive API + Paylocity API → ClickUp (status update)
```

The Streamlit demo simulates the ClickUp task mapping and Drive folder provisioning steps, including the collision/retry path. No live ClickUp, Drive, or payroll systems are touched.
