# NEXORA task API

The local brain now exposes a persistent SQLite-backed task API. The database defaults to `~/.nexora/tasks.sqlite3`; set `NEXORA_DATA_DIR` to choose another user-data directory.

All endpoints require the existing local brain access token in the `X-Annu-Token` header.

## Endpoints

- `GET /tasks?status=awaiting_approval&limit=100` — list tasks.
- `GET /tasks/{task_id}` — retrieve one task.
- `POST /tasks` — create a task. Body: `{"title":"Prepare video export","agent_id":"maya","payload":{"format":"1080x1920"}}`. Every API-created task starts as `awaiting_approval`.
- `POST /tasks/{task_id}/approve` — explicit approval; moves the task to `queued`.
- `POST /tasks/{task_id}/start` — moves an approved queued task to `running`.
- `POST /tasks/{task_id}/complete` — body must contain a verification object with `verified: true`.
- `POST /tasks/{task_id}/fail` — body: `{"reason":"..."}`.
- `POST /tasks/{task_id}/cancel` — cancel a non-terminal task.

## Important safety boundary

These endpoints track task state only. They do not run shell commands, browser actions, edit files, upload videos or publish content. A future capability-limited adapter must obtain approval, perform the action, independently verify the result, and only then submit completion evidence. The `verified` field is an assertion from the authenticated caller, not cryptographic proof; do not expose the token or API to an untrusted network.

## Local check

```powershell
py -m unittest discover -s tests -v
```

The GitHub Actions workflow also compiles the Python modules and runs the task manager tests on pushes and pull requests to `nexora-phase1-core`.
