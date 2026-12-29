"""Tests for the NEXORA approval-aware task store.

Run: py -m unittest discover -s tests -v
"""
import tempfile
import unittest
from pathlib import Path

from nexora_task_manager import TaskStateError, TaskStore


class TaskStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = TaskStore(Path(self.temp_dir.name) / "tasks.sqlite3")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_approval_is_required_before_start(self):
        task = self.store.create("Publish video", "maya", {"target": "youtube"})
        self.assertEqual(task["status"], "awaiting_approval")
        with self.assertRaises(TaskStateError):
            self.store.start(task["task_id"])

        approved = self.store.approve(task["task_id"])
        self.assertEqual(approved["status"], "queued")
        self.assertIsNotNone(approved["approved_at"])

        running = self.store.start(task["task_id"])
        self.assertEqual(running["status"], "running")

    def test_success_requires_verified_result(self):
        task = self.store.create("Render preview", "maya", approval_required=False)
        self.store.start(task["task_id"])
        with self.assertRaises(ValueError):
            self.store.complete(task["task_id"], {"verified": False})
        done = self.store.complete(task["task_id"], {"verified": True, "output": "preview.mp4"})
        self.assertEqual(done["status"], "succeeded")
        self.assertTrue(done["result"]["verified"])

    def test_failure_and_cancel_transitions(self):
        failed = self.store.create("Test task", "ryan", approval_required=False)
        self.store.start(failed["task_id"])
        self.assertEqual(self.store.fail(failed["task_id"], "Build failed")["status"], "failed")

        cancelled = self.store.create("Another task", "maya")
        self.assertEqual(self.store.cancel(cancelled["task_id"])["status"], "cancelled")

    def test_terminal_task_cannot_restart(self):
        task = self.store.create("One-shot task", "nexora", approval_required=False)
        self.store.start(task["task_id"])
        self.store.complete(task["task_id"], {"verified": True})
        with self.assertRaises(TaskStateError):
            self.store.start(task["task_id"])

    def test_payload_persists_across_store_instances(self):
        task = self.store.create("Remember this", "nexora", {"priority": "high"})
        reopened = TaskStore(self.store.db_path)
        loaded = reopened.get(task["task_id"])
        self.assertEqual(loaded["payload"], {"priority": "high"})


if __name__ == "__main__":
    unittest.main()
