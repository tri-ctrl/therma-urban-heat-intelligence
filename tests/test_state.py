import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_status import ROOT, ready_tasks, validate_state
from update_state import update


class StateTests(unittest.TestCase):
    def setUp(self):
        self.document = json.loads((ROOT / "docs/TASK_STATUS.json").read_text())
        # Keep the original schema-2 compatibility suite independent of live gates.
        self.document["schema_version"] = 2
        self.document.pop("gates", None)
        self.document.pop("dependency_authorization", None)
        for task in self.document["tasks"]:
            for field in ("dependencies", "completion_gates", "validation_gate", "completion_scope", "mode"):
                task.pop(field, None)
            task.update(status="pending", evidence=[], blockers=[])

    def test_roadmap_preserves_baseline_and_extends_existing_ids(self):
        self.assertEqual(list(validate_state(self.document)), [f"TH-{n:03}" for n in range(1, 33)])
        self.assertEqual([t["id"] for t in ready_tasks(self.document)], ["TH-001"])

    def test_rejects_cycles_and_unknown_dependencies(self):
        for dependency in ("TH-002", "TH-999"):
            with self.subTest(dependency=dependency):
                document = copy.deepcopy(self.document)
                document["tasks"][0]["depends_on"] = [dependency]
                with self.assertRaises(ValueError):
                    validate_state(document)

    def test_rejects_duplicate_ids(self):
        self.document["tasks"][1]["id"] = "TH-001"
        with self.assertRaises(ValueError):
            validate_state(self.document)

    def test_completion_requires_evidence_and_complete_dependencies(self):
        self.document["tasks"][1].update(status="completed", evidence=["test command passed"])
        with self.assertRaisesRegex(ValueError, "incomplete"):
            validate_state(self.document)
        self.document["tasks"][1]["status"] = "pending"
        self.document["tasks"][0]["status"] = "completed"
        with self.assertRaisesRegex(ValueError, "evidence"):
            validate_state(self.document)

    def test_blocked_requires_reproduction(self):
        self.document["tasks"][0]["status"] = "blocked"
        with self.assertRaisesRegex(ValueError, "reason"):
            validate_state(self.document)

    def test_atomic_update_preserves_history_and_rejects_unready_task(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "docs").mkdir()
            (root / "docs/TASK_STATUS.json").write_text(json.dumps(self.document))
            (root / "SESSION_STATE.md").write_text("Existing user notes\n")
            (root / "docs/TASK_STATUS.json").chmod(0o644)
            (root / "SESSION_STATE.md").chmod(0o640)
            with self.assertRaises(ValueError):
                update(root, "TH-002", "in_progress", [], [], "premature")
            update(root, "TH-001", "in_progress", ["inspection"], [], "Reconciled")
            update(root, "TH-001", "completed", ["unit tests passed"], [], "Complete")
            result = json.loads((root / "docs/TASK_STATUS.json").read_text())
            self.assertEqual(len(result["tasks"][0]["evidence"]), 2)
            self.assertTrue((root / "SESSION_STATE.md").read_text().startswith("Existing user notes\n"))
            self.assertEqual([t["id"] for t in ready_tasks(result)], ["TH-002", "TH-003"])
            self.assertEqual(len(list(root.glob("docs/*"))), 1)
            self.assertEqual((root / "docs/TASK_STATUS.json").stat().st_mode & 0o777, 0o644)
            self.assertEqual((root / "SESSION_STATE.md").stat().st_mode & 0o777, 0o640)


if __name__ == "__main__":
    unittest.main()
