# Workflow: HR Intake → ClickUp Task → Drive Provisioning

## Mermaid Diagram

```mermaid
graph LR
    A[Trigger: Form Submitted] --> B[Input: Intake Record\nName, Site, Role,\nStart Date, Manager, Request Type]
    B --> C[Process: Validate Required Fields]
    C --> D[Process: AI Checklist + Compliance Flags\nclaude-haiku-4-5-20251001]
    D --> E[Process: Drive Folder Provisioning\nwith collision retry]
    E --> F[Output: ClickUp Task Created]
    E --> G[Output: Drive Folder Structure]
    F --> H[Output: Notification to Manager]
    G --> H
    H --> I[Verify: Activity Log / Dashboard]
```

## Step-by-Step

| Step | Actor | Action |
|------|-------|--------|
| 1 | HR / Site Manager | Submits intake form (onboarding, change request, or compliance doc) |
| 2 | Automation | Validates submission against required fields for that request type; flags incomplete records instead of failing silently |
| 3 | Claude API | Reads submission + mapped task, returns checklist and compliance flags as JSON |
| 4 | Automation | Maps submission to a ClickUp task: list, status, custom fields, assignee, due date |
| 5 | Automation | Provisions a Google Drive folder for the employee; on name collision, auto-resolves with a versioned suffix and logs the retry |
| 6 | ClickUp | Task appears on the board grouped by site and status |
| 7 | Automation | Sends notification to the assigned manager |
| 8 | Dashboard | Activity log records every step, including any retry/error-handling event |

## Error Handling

Two failure modes are simulated explicitly rather than glossed over:

1. **Incomplete submission** — missing required fields for the request type stop the pipeline before a task is created. The submission is surfaced on the dashboard as flagged, not silently dropped.
2. **Drive folder name collision** — if two requests would resolve to the same folder path (e.g. same employee name re-submitted), the automation appends a version suffix and logs the resolution step in the activity log, mirroring how a production Zap/Make scenario should retry rather than overwrite or fail midway.

## Production Mapping

In production, each step in this diagram maps to a real integration:

- **Trigger** → ClickUp Form submission
- **Process** → ClickUp Automation/Webhook → Make or Zapier scenario
- **Output** → Google Drive API (folder creation) + Paylocity API (HRIS sync) → ClickUp status update
- **Verify** → ClickUp activity feed + Make/Zapier run history, audited against least-privilege scopes
