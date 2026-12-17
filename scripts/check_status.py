"""Validate the shared task graph without relying on Python assertions."""

import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
STATUSES = ("pending", "in_progress", "blocked", "completed")
TYPES = {"ENGINEERING", "DATA_AVAILABLE", "EXPLORATORY_ALLOWED", "SCIENTIFIC_COMPARABILITY",
         "SCIENTIFIC_REVIEW", "INDEPENDENT_VALIDATION", "RELEASE_APPROVAL"}
PHASES = {"IMPLEMENTATION", "SCIENTIFIC_EXECUTION", "RELEASE"}
SATISFIED = {"ENGINEERING": "COMPLETED", "DATA_AVAILABLE": "AVAILABLE",
             "EXPLORATORY_ALLOWED": "ALLOWED", "SCIENTIFIC_COMPARABILITY": "APPROVED",
             "SCIENTIFIC_REVIEW": "APPROVED", "INDEPENDENT_VALIDATION": "VALIDATED",
             "RELEASE_APPROVAL": "APPROVED"}


def validate_edges(task_id, edges):
    if not isinstance(edges, list):
        raise ValueError(f"{task_id}: invalid typed dependencies")
    identities = set()
    for d in edges:
        if (not isinstance(d, dict) or d.get("type") not in TYPES or d.get("phase") not in PHASES
                or not isinstance(d.get("target"), str) or not d["target"]
                or not isinstance(d.get("rationale"), str) or not d["rationale"].strip()):
            raise ValueError(f"{task_id}: invalid typed dependency")
        identity = (d["target"], d["type"], d["phase"])
        if identity in identities:
            raise ValueError(f"{task_id}: duplicate typed dependency")
        identities.add(identity)


def dependencies(document, task, phase="IMPLEMENTATION"):
    if document["schema_version"] == 2 or "dependencies" not in task:
        return [{"target": d, "type": "ENGINEERING", "phase": "IMPLEMENTATION"}
                for d in task["depends_on"]] if phase == "IMPLEMENTATION" else []
    return [d for d in task["dependencies"] if d["phase"] == phase]


def satisfied(document, by_id, dependency):
    target = dependency["target"]
    if target in by_id:
        return dependency["type"] == "ENGINEERING" and by_id[target]["status"] == "completed"
    gate = document.get("gates", {}).get(target, {})
    return (dependency["type"] in gate.get("types", [])
            and gate.get("status") == SATISFIED[dependency["type"]]
            and bool(gate.get("evidence")))


def unmet_dependencies(document, task_id, phase="IMPLEMENTATION"):
    if phase not in PHASES:
        raise ValueError("Unknown dependency phase")
    by_id = validate_state(document)
    return [d for d in dependencies(document, by_id[task_id], phase)
            if not satisfied(document, by_id, d)]


def validate_state(document):
    if not isinstance(document, dict) or document.get("schema_version") not in (2, 3):
        raise ValueError("Task state must use schema_version 2 or 3")
    tasks = document.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        raise ValueError("tasks must be a nonempty list")
    by_id = {}
    for task in tasks:
        task_id = task.get("id", "")
        if not re.fullmatch(r"TH-\d{3}", task_id) or task_id in by_id:
            raise ValueError("Task IDs must be unique TH-NNN identifiers")
        for field in ("title", "acceptance", "depends_on", "evidence", "blockers", "status"):
            if field not in task:
                raise ValueError(f"{task_id}: missing {field}")
        for field in ("acceptance", "depends_on", "evidence", "blockers"):
            values = task[field]
            if not isinstance(values, list) or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError(f"{task_id}: {field} must contain nonempty strings")
        if not task["acceptance"] or task["status"] not in STATUSES:
            raise ValueError(f"{task_id}: invalid acceptance or status")
        if task["status"] == "blocked" and not task["blockers"]:
            raise ValueError(f"{task_id}: blocked task requires a reason and reproduction")
        if task["status"] == "completed" and (not task["evidence"] or task["blockers"]):
            raise ValueError(f"{task_id}: completed task requires evidence and no blockers")
        by_id[task_id] = task
    gates = document.get("gates", {})
    if not isinstance(gates, dict) or (gates and document["schema_version"] != 3):
        raise ValueError("Typed gates require schema_version 3")
    for gate_id, gate in gates.items():
        if gate_id in by_id or not isinstance(gate, dict):
            raise ValueError("Gate IDs must be distinct from task IDs")
        for field in ("evidence", "blockers"):
            values = gate.get(field)
            if not isinstance(values, list) or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError(f"{gate_id}: {field} must contain nonempty strings")
        kinds = gate.get("types", [])
        if not kinds or any(t not in TYPES for t in kinds):
            raise ValueError(f"{gate_id}: invalid gate types")
        if gate.get("owner") is not None and gate["owner"] not in by_id:
            raise ValueError(f"{gate_id}: unknown gate owner")
        if gate.get("status") not in set(SATISFIED.values()) | {"PENDING_REVIEW", "BLOCKED", "NOT_PERFORMED", "UNAVAILABLE"}:
            raise ValueError(f"{gate_id}: invalid gate status")
        if gate["status"] in SATISFIED.values() and not gate.get("evidence"):
            raise ValueError(f"{gate_id}: satisfied gate requires evidence")
        if gate["status"] in SATISFIED.values() and any(SATISFIED[t] != gate["status"] for t in kinds):
            raise ValueError(f"{gate_id}: status does not satisfy gate types")
        if gate["status"] == "BLOCKED" and not gate.get("blockers"):
            raise ValueError(f"{gate_id}: blocked gate requires reason and reproduction")
        validate_edges(gate_id, gate.get("dependencies", []))
    for task in tasks:
        if "dependencies" in task:
            if document["schema_version"] != 3 or not isinstance(task["dependencies"], list):
                raise ValueError("Typed dependencies require schema_version 3")
            validate_edges(task["id"], task["dependencies"])
            # Original edges remain an auditable, mandatory engineering prerequisite.
            targets = {d["target"] for d in dependencies(document, task) if d["type"] == "ENGINEERING"}
            if any(d not in targets and d + "-E" not in targets for d in task["depends_on"]):
                raise ValueError(f"{task['id']}: original dependency bypass")
            for d in task["depends_on"]:
                if d not in targets and gates.get(d + "-E", {}).get("owner") != d:
                    raise ValueError(f"{task['id']}: engineering gate owner mismatch")
        for gate_id in task.get("completion_gates", []):
            if gate_id not in gates:
                raise ValueError(f"{task['id']}: unknown completion gate")
            if task["status"] == "completed" and gates[gate_id]["status"] not in SATISFIED.values():
                raise ValueError(f"{task['id']}: completion gate {gate_id} incomplete")
    visiting, visited = set(), set()

    def visit(task_id):
        if task_id in visiting:
            raise ValueError(f"Dependency cycle at {task_id}")
        if task_id in visited:
            return
        visiting.add(task_id)
        task = by_id.get(task_id, gates.get(task_id))
        edges = ([d for phase in PHASES for d in dependencies(document, task, phase)]
                 if task_id in by_id else task.get("dependencies", []))
        for dependency in edges:
            target = dependency.get("target")
            if target not in by_id and target not in gates:
                raise ValueError(f"{task_id}: unknown dependency {target}")
            if dependency.get("type") not in TYPES or (target in by_id and dependency["type"] != "ENGINEERING") or (target in gates and dependency["type"] not in gates[target]["types"]):
                raise ValueError(f"{task_id}: dependency type mismatch")
            visit(target)
            required = (task_id in by_id and dependency["phase"] == "IMPLEMENTATION" and task["status"] in ("in_progress", "completed")) or (task_id in gates and task["status"] in SATISFIED.values())
            if required and not satisfied(document, by_id, dependency):
                raise ValueError(f"{task_id}: dependency {target} is incomplete")
        visiting.remove(task_id)
        visited.add(task_id)

    for task_id in list(by_id) + list(gates):
        visit(task_id)
    if sum(t["status"] == "in_progress" for t in tasks) > 1:
        raise ValueError("Reconcile the active task before starting another")
    return by_id


def ready_tasks(document):
    by_id = validate_state(document)
    return sorted(
        (t for t in document["tasks"] if t["status"] == "pending"
         and all(satisfied(document, by_id, d) for d in dependencies(document, t))),
        key=lambda task: task["id"],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", type=Path, default=ROOT / "docs/TASK_STATUS.json")
    args = parser.parse_args()
    try:
        document = json.loads(args.path.read_text())
        validate_state(document)
        for status in STATUSES:
            print(status, sum(t["status"] == status for t in document["tasks"]))
        active = [t["id"] for t in document["tasks"] if t["status"] == "in_progress"]
        print("Reconcile:", ", ".join(active) or "none")
        print("Ready:", ", ".join(t["id"] for t in ready_tasks(document)) or "none")
    except (ValueError, OSError, TypeError, KeyError) as exc:
        print(f"Invalid task state: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
