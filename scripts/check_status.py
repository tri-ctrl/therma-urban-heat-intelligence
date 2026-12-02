from pathlib import Path
import json
p = Path(__file__).resolve().parents[1] / "docs/TASK_STATUS.json"
tasks = json.loads(p.read_text())["tasks"]
by_id = {t["id"]: t for t in tasks}
assert len(by_id) == len(tasks)
for t in tasks:
    assert all(d in by_id for d in t["depends_on"])
    assert t["status"] in {"pending", "in_progress", "blocked", "completed"}
    if t["status"] == "completed":
        assert t["evidence"] and all(by_id[d]["status"] == "completed" for d in t["depends_on"])
ready = [t for t in tasks if t["status"] == "pending" and all(by_id[d]["status"] == "completed" for d in t["depends_on"])]
for s in ("pending", "in_progress", "blocked", "completed"):
    print(s, sum(t["status"] == s for t in tasks))
print("Ready:", ", ".join(t["id"] for t in ready) or "none")
