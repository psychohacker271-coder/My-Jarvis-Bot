# NEXORA Phase 1 — implementation status

Branch: `nexora-phase1-core`

## Added in this phase

- `nexora_task_manager.py`: standard-library SQLite task lifecycle store.
- `tests/test_nexora_task_manager.py`: unit tests for approval gating, valid state transitions, verified-result requirement, cancellation and persistence.

## Safety behavior

- New tasks default to `awaiting_approval`.
- A task requiring approval cannot transition to `running` until `approve()` succeeds.
- Only running tasks can be marked successful or failed.
- A success transition requires a result object containing `verified: true`.
- Terminal tasks cannot be restarted.
- The task store never executes shell commands, browser actions, file changes, uploads or publishing. Those require separate capability-limited adapters and explicit permission checks.

## Current limitations

This is a backend foundation, not yet wired into the FastAPI routes or the React/Tauri UI. No automation action is executed by this module. The tests have been added but must be run in the target Windows development environment before this phase is considered validated.

## Run locally

From the repository root:

```powershell
py -m unittest discover -s tests -v
```

The module uses only Python's standard library. It creates the SQLite database at the path supplied to `TaskStore`; the caller should use a user-data directory such as `%LOCALAPPDATA%\\NEXORA\\tasks.sqlite3`, not the source tree, for production use.
