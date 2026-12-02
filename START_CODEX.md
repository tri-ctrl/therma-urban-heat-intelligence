# Start and resume
Extract into a new directory or review a diff before merging into an existing repository. Do not overwrite existing agent files blindly.

```sh
cd /path/to/THERMA-2.0
git init
git add .
git commit -m "Add THERMA 2.0 design baseline"
codex
```
Paste: Read AGENTS.md, SESSION_STATE.md, docs/TASK_STATUS.json and the specifications. Inspect prototype/index.html. Implement the next dependency-ready task, run acceptance tests, update persistent state, and continue independent ready tasks within this session. Stop at approval gates or execution limits. Do not deploy externally.

Noninteractive resume (from project root):
```sh
codex exec "Read AGENTS.md and SESSION_STATE.md and docs/TASK_STATUS.json. Reconcile interrupted work. Implement dependency-ready tasks with tests and persistent state updates until blocked or session limits."
```
Check state: `python3 scripts/check_status.py`. This is not a background scheduler; repeated sessions require a new invocation. Use normal sandbox permissions and review changes.

Docker scaffold update: read docs/DOCKER_DEVELOPMENT.md before implementation. Use compose.yaml and Makefile as the shared baseline. Docker runtime validation is pending; no task has been completed by this update.
