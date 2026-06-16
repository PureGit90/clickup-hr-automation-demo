"""
clickup_automation.py

Validation, ClickUp task mapping, Google Drive folder simulation, and
AI-generated onboarding checklist for the car wash HR workflow demo.
"""

import os
import json
import re
from datetime import datetime, timedelta

REQUIRED_FIELDS = {
    "onboarding": ["employee_name", "site", "role", "start_date", "manager"],
    "change_request": ["employee_name", "site", "manager", "change_details"],
    "compliance_doc": ["employee_name", "site", "manager", "compliance_doc_type"],
}

CLICKUP_LISTS = {
    "onboarding": "New Hire Onboarding",
    "change_request": "Employee Change Requests",
    "compliance_doc": "Compliance & Certifications",
}

DUE_DATE_OFFSET_DAYS = {
    "onboarding": -3,
    "change_request": 5,
    "compliance_doc": 7,
}

_FOLDER_REGISTRY = set()


def validate_submission(submission: dict) -> dict:
    """Check a submission against required fields for its request type."""
    request_type = submission.get("request_type")
    if request_type not in REQUIRED_FIELDS:
        return {"valid": False, "missing_fields": [], "error": f"Unknown request type: {request_type}"}

    required = REQUIRED_FIELDS[request_type]
    missing = [field for field in required if not submission.get(field)]

    if missing:
        return {"valid": False, "missing_fields": missing, "error": None}
    return {"valid": True, "missing_fields": [], "error": None}


def _slugify(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "_", value).strip("_")


def build_clickup_task(submission: dict) -> dict:
    """Map a validated submission to a simulated ClickUp task object."""
    request_type = submission["request_type"]
    start_date = submission.get("start_date", datetime.today().strftime("%Y-%m-%d"))

    try:
        anchor_date = datetime.strptime(start_date, "%Y-%m-%d")
    except ValueError:
        anchor_date = datetime.today()

    due_date = anchor_date + timedelta(days=DUE_DATE_OFFSET_DAYS[request_type])

    task = {
        "task_id": f"CU-{abs(hash(submission.get('submission_id', submission['employee_name']))) % 100000}",
        "list": CLICKUP_LISTS[request_type],
        "title": _task_title(submission),
        "status": "To Do",
        "assignee": submission.get("manager"),
        "site": submission.get("site"),
        "due_date": due_date.strftime("%Y-%m-%d"),
        "custom_fields": {
            "Request Type": request_type.replace("_", " ").title(),
            "Site": submission.get("site"),
            "Role": submission.get("role", "N/A"),
            "Start Date": submission.get("start_date", "N/A"),
        },
    }
    return task


def _task_title(submission: dict) -> str:
    request_type = submission["request_type"]
    name = submission["employee_name"]
    if request_type == "onboarding":
        return f"Onboard {name} — {submission.get('role', 'New Hire')}"
    if request_type == "change_request":
        return f"Change Request: {name} — {submission.get('change_details', 'Unspecified')}"
    return f"Compliance: {name} — {submission.get('compliance_doc_type', 'Document Renewal')}"


def provision_drive_folder(submission: dict) -> dict:
    """Generate a deterministic mock Google Drive folder path with collision handling."""
    site_slug = _slugify(submission.get("site", "Unassigned"))
    name_slug = _slugify(submission.get("employee_name", "Unknown"))
    date_slug = submission.get("start_date", datetime.today().strftime("%Y-%m-%d"))

    base_path = f"/HR/{site_slug}/{name_slug}_{date_slug}"
    folder_path = base_path
    retry_log = []

    suffix = 1
    while folder_path in _FOLDER_REGISTRY:
        retry_log.append(
            f"Folder collision at '{folder_path}' — retrying with suffix _v{suffix + 1}"
        )
        folder_path = f"{base_path}_v{suffix + 1}"
        suffix += 1

    _FOLDER_REGISTRY.add(folder_path)

    folder_id = f"drive-{abs(hash(folder_path)) % 10_000_000}"
    subfolders = ["Onboarding Docs", "Compliance", "ID Verification"]

    return {
        "folder_path": folder_path,
        "folder_id": folder_id,
        "subfolders": [f"{folder_path}/{sub}" for sub in subfolders],
        "retried": len(retry_log) > 0,
        "retry_log": retry_log,
    }


def reset_folder_registry() -> None:
    """Clear the in-memory folder registry (used when reloading sample data)."""
    _FOLDER_REGISTRY.clear()


def _mock_summarize_workflow(submission: dict, task: dict) -> dict:
    """Canned checklist output used when no Anthropic API key is configured."""
    request_type = submission["request_type"]

    if request_type == "onboarding":
        checklist = [
            "Collect signed offer letter and I-9 documentation",
            "Verify ID and eligibility to work",
            f"Schedule first-day orientation with {submission.get('manager', 'manager')}",
            "Issue uniform and site access badge",
            "Add to payroll system before first pay cycle",
        ]
        flags = ["I-9 must be completed within 3 business days of start date"]
    elif request_type == "change_request":
        checklist = [
            f"Confirm change request details: {submission.get('change_details', 'N/A')}",
            "Verify employee identity before applying change",
            "Update HRIS / payroll record",
            "Notify employee once change is confirmed",
        ]
        flags = ["Direct deposit changes require secondary verification before processing"]
    else:
        checklist = [
            f"Confirm renewal requirement: {submission.get('compliance_doc_type', 'N/A')}",
            "Request updated documentation from employee",
            "Verify document against compliance checklist",
            "Update certification expiration date on file",
        ]
        flags = ["Missing renewal before expiration date blocks shift scheduling"]

    return {
        "checklist": checklist,
        "compliance_flags": flags,
        "demo_mode": True,
    }


def summarize_workflow(submission: dict, task: dict, api_key: str = None) -> dict:
    """Generate a human-readable checklist and compliance flags via Claude, with mock fallback."""
    resolved_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not resolved_key:
        return _mock_summarize_workflow(submission, task)

    try:
        import anthropic

        client = anthropic.Anthropic(api_key=resolved_key)
        system_prompt = (
            "You are an HR operations assistant for a multi-site car wash company. "
            "Given an intake submission and its mapped ClickUp task, produce a short "
            "actionable checklist and flag any missing compliance items. "
            "Return JSON only: "
            '{"checklist": ["..."], "compliance_flags": ["..."]}'
        )
        user_message = (
            f"Submission:\n{json.dumps(submission, indent=2)}\n\n"
            f"Mapped task:\n{json.dumps(task, indent=2)}\n\n"
            "Return only JSON matching the schema described in your instructions."
        )
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=512,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}],
        )
        raw = response.content[0].text.strip()
        if raw.startswith("```"):
            lines = raw.splitlines()
            raw = "\n".join(line for line in lines if not line.startswith("```")).strip()

        parsed = json.loads(raw)
        parsed["demo_mode"] = False
        return parsed

    except Exception as exc:  # noqa: BLE001
        fallback = _mock_summarize_workflow(submission, task)
        fallback["error"] = f"Claude API call failed, showing mock output: {exc}"
        return fallback


def process_submission(submission: dict, api_key: str = None) -> dict:
    """Run the full pipeline for one submission: validate, map, provision, summarize, log."""
    log = []
    validation = validate_submission(submission)
    log.append({
        "step": "Validation",
        "status": "ok" if validation["valid"] else "failed",
        "detail": (
            "All required fields present"
            if validation["valid"]
            else f"Missing fields: {', '.join(validation['missing_fields'])}"
        ),
    })

    if not validation["valid"]:
        return {"submission": submission, "validation": validation, "log": log, "success": False}

    task = build_clickup_task(submission)
    log.append({
        "step": "ClickUp task created",
        "status": "ok",
        "detail": f"{task['task_id']} in '{task['list']}' — assigned to {task['assignee']}",
    })

    drive = provision_drive_folder(submission)
    if drive["retried"]:
        for entry in drive["retry_log"]:
            log.append({"step": "Drive sync retry", "status": "warning", "detail": entry})
    log.append({
        "step": "Drive folder created",
        "status": "ok",
        "detail": f"{drive['folder_path']} ({len(drive['subfolders'])} subfolders)",
    })

    summary = summarize_workflow(submission, task, api_key=api_key)
    log.append({
        "step": "AI checklist generated",
        "status": "ok",
        "detail": f"{len(summary.get('checklist', []))} checklist items, "
                  f"{len(summary.get('compliance_flags', []))} compliance flags"
                  + (" (demo mode)" if summary.get("demo_mode") else ""),
    })

    log.append({
        "step": "Notification sent",
        "status": "ok",
        "detail": f"Notified {task['assignee']} of new {submission['request_type'].replace('_', ' ')} task",
    })

    return {
        "submission": submission,
        "validation": validation,
        "task": task,
        "drive": drive,
        "summary": summary,
        "log": log,
        "success": True,
    }
