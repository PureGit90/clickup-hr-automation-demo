import os
import json
import streamlit as st

from clickup_automation import process_submission, reset_folder_registry

st.set_page_config(page_title="HR Workflow Automation — Car Wash Ops", layout="wide")

SAMPLE_PATH = os.path.join(os.path.dirname(__file__), "sample_data", "sample_submissions.json")

REQUEST_TYPE_LABELS = {
    "onboarding": "Onboarding",
    "change_request": "Change Request",
    "compliance_doc": "Compliance Doc Renewal",
}


def load_sample_data():
    with open(SAMPLE_PATH) as f:
        return json.load(f)


if "results" not in st.session_state:
    reset_folder_registry()
    st.session_state.results = [process_submission(s) for s in load_sample_data()]

st.title("HR Operations Automation — New Hire & Compliance Workflow")
st.caption(
    "Demo runs entirely on sandboxed sample data. No connection to a live ClickUp workspace, "
    "Google Drive, or payroll system — matching the access-control approach requested for this engagement."
)

with st.sidebar:
    st.header("Submit Intake")
    with st.form("intake_form"):
        employee_name = st.text_input("Employee Name", "Jordan Kim")
        site = st.selectbox(
            "Site / Location",
            ["Westgate Express Wash", "Riverside Auto Spa", "Sunset Hand Wash Co."],
        )
        role = st.text_input("Role", "Site Attendant")
        start_date = st.text_input("Start Date (YYYY-MM-DD)", "2026-07-01")
        manager = st.text_input("Manager", "Priya Nair")
        request_type = st.selectbox(
            "Request Type",
            list(REQUEST_TYPE_LABELS.keys()),
            format_func=lambda k: REQUEST_TYPE_LABELS[k],
        )

        extra_field = None
        if request_type == "change_request":
            extra_field = st.text_input("Change Details", "Update emergency contact")
        elif request_type == "compliance_doc":
            extra_field = st.text_input("Compliance Doc Type", "Food handler permit renewal")

        submitted = st.form_submit_button("Submit Intake")

    st.divider()
    if st.button("Load Sample Submission"):
        sample = load_sample_data()[len(st.session_state.results) % len(load_sample_data())]
        st.session_state.results.append(process_submission(sample))
        st.rerun()

    if st.button("Reset Demo Data"):
        reset_folder_registry()
        st.session_state.results = [process_submission(s) for s in load_sample_data()]
        st.rerun()

    api_key_present = bool(os.environ.get("ANTHROPIC_API_KEY"))
    st.divider()
    st.caption(
        "AI checklist mode: "
        + ("Live Claude API" if api_key_present else "Demo mode (no ANTHROPIC_API_KEY set)")
    )

if submitted:
    submission = {
        "submission_id": f"SUB-MANUAL-{len(st.session_state.results) + 1}",
        "employee_name": employee_name,
        "site": site,
        "role": role,
        "start_date": start_date,
        "manager": manager,
        "request_type": request_type,
    }
    if request_type == "change_request":
        submission["change_details"] = extra_field
    elif request_type == "compliance_doc":
        submission["compliance_doc_type"] = extra_field

    st.session_state.results.append(process_submission(submission))
    st.success(f"Submission processed for {employee_name}")

results = st.session_state.results

tab_board, tab_drive, tab_log = st.tabs(["ClickUp Board", "Drive Folder Structure", "Activity / Sync Log"])

with tab_board:
    st.subheader("Tasks by Site")
    sites = sorted({r["task"]["site"] for r in results if r["success"]})

    for site in sites:
        st.markdown(f"### {site}")
        cols = st.columns(3)
        site_tasks = [r for r in results if r["success"] and r["task"]["site"] == site]
        for i, r in enumerate(site_tasks):
            task = r["task"]
            with cols[i % 3]:
                st.markdown(f"**{task['title']}**")
                st.caption(f"`{task['task_id']}` · {task['list']}")
                st.write(f"Status: **{task['status']}**")
                st.write(f"Assignee: {task['assignee']}")
                st.write(f"Due: {task['due_date']}")
                with st.expander("Custom fields"):
                    st.json(task["custom_fields"])
                with st.expander("AI checklist"):
                    summary = r["summary"]
                    for item in summary.get("checklist", []):
                        st.write(f"- {item}")
                    if summary.get("compliance_flags"):
                        st.warning("\n".join(summary["compliance_flags"]))
        st.divider()

    failed = [r for r in results if not r["success"]]
    if failed:
        st.subheader("Flagged Submissions (Validation Failed)")
        for r in failed:
            st.error(
                f"{r['submission'].get('employee_name', 'Unknown')} — "
                f"missing: {', '.join(r['validation']['missing_fields'])}"
            )

with tab_drive:
    st.subheader("Provisioned Drive Folders")
    for r in results:
        if not r["success"]:
            continue
        drive = r["drive"]
        submission = r["submission"]
        label = f"{submission['employee_name']} ({submission['site']})"
        retry_badge = " — retried after collision" if drive["retried"] else ""
        with st.expander(f"{label}{retry_badge}"):
            st.code(drive["folder_path"])
            for sub in drive["subfolders"]:
                st.write(f"  └── {sub.split('/')[-1]}")
            st.caption(f"Folder ID: {drive['folder_id']}")
            if drive["retried"]:
                for entry in drive["retry_log"]:
                    st.warning(entry)

with tab_log:
    st.subheader("Integration Activity Log")
    for r in results:
        submission = r["submission"]
        st.markdown(f"**{submission.get('employee_name', 'Unknown')}** — {submission.get('request_type', 'unknown').replace('_', ' ').title()}")
        for entry in r["log"]:
            icon = {"ok": "✅", "warning": "⚠️", "failed": "❌"}.get(entry["status"], "•")
            st.write(f"{icon} {entry['step']}: {entry['detail']}")
        st.divider()

st.caption(
    "Production architecture: ClickUp Form → ClickUp Automation/Webhook → Make/Zapier → "
    "Google Drive API + Paylocity API → ClickUp (status update). This demo simulates each "
    "step against dummy data only."
)
