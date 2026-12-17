"""Append evidence and update task/session files using atomic replacements."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile

from check_status import ROOT, STATUSES, ready_tasks, validate_state


def atomic_write(path, content):
    descriptor, name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        if path.exists():
            os.fchmod(descriptor, path.stat().st_mode & 0o777)
        with os.fdopen(descriptor, "w") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def update(root, task_id, status, evidence, blockers, summary):
    task_path = root / "docs/TASK_STATUS.json"
    session_path = root / "SESSION_STATE.md"
    document = json.loads(task_path.read_text())
    by_id = validate_state(document)
    task = by_id[task_id]
    if status == "in_progress" and task["status"] == "pending":
        ready = ready_tasks(document)
        if not ready or ready[0]["id"] != task_id:
            raise ValueError("Select the lowest-numbered dependency-ready task")
    if task["status"] == "completed" and status != "completed":
        raise ValueError("Reopening a completed task requires explicit tracker review")
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    task["status"] = status
    task["evidence"].extend(f"{timestamp}: {item}" for item in evidence)
    task["blockers"] = blockers
    validate_state(document)
    next_ids = ", ".join(t["id"] for t in ready_tasks(document)) or "none"
    session = session_path.read_text()
    session += f"\n## {timestamp} — {task_id} {status}\n{summary}\n"
    session += "\n".join(f"- {item}" for item in evidence) + "\n"
    if blockers:
        session += "Blockers: " + "; ".join(blockers) + "\n"
    session += f"Next dependency-ready tasks: {next_ids}.\n"
    # Each file is individually atomic; JSON is authoritative if interrupted
    # between replacements. The operating contract requires a single writer.
    atomic_write(task_path, json.dumps(document, indent=2) + "\n")
    atomic_write(session_path, session)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task_id")
    parser.add_argument("status", choices=STATUSES)
    parser.add_argument("--evidence", action="append", default=[])
    parser.add_argument("--blocker", action="append", default=[])
    parser.add_argument("--summary", required=True)
    args = parser.parse_args()
    update(ROOT, args.task_id, args.status, args.evidence, args.blocker, args.summary)


if __name__ == "__main__":
    main()
