"""API, auth-persistence, and secret-redaction tests for nexora_local_brain."""
from __future__ import annotations

import json
import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    import httpx
    from fastapi.testclient import TestClient
    import nexora_local_brain as brain
    HAS_API_DEPS = True
except ImportError:
    HAS_API_DEPS = False


class _FakeAsyncResponse:
    def __init__(self, status_code: int = 200, payload: dict | None = None, text: str = "", lines: list[str] | None = None):
        self.status_code = status_code
        self._payload = payload or {}
        self.text = text or json.dumps(self._payload)
        self._lines = lines or []

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            req = httpx.Request("POST", "http://127.0.0.1:11434/api/chat")
            resp = httpx.Response(self.status_code, text=self.text, request=req)
            raise httpx.HTTPStatusError(f"HTTP {self.status_code}", request=req, response=resp)

    def json(self) -> dict:
        return self._payload

    async def aread(self) -> bytes:
        return self.text.encode("utf-8")

    async def aiter_lines(self):
        for line in self._lines:
            yield line


class _FakeStreamContext:
    def __init__(self, response: _FakeAsyncResponse):
        self._response = response

    async def __aenter__(self) -> _FakeAsyncResponse:
        return self._response

    async def __aexit__(self, exc_type, exc, tb) -> None:
        return None


def _parse_ndjson(raw: str) -> list[dict]:
    return [json.loads(line) for line in raw.splitlines() if line.strip()]


@unittest.skipUnless(HAS_API_DEPS, "fastapi and httpx are required for Local Brain API tests")
class LocalBrainApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.test_token = "test-secret-token-value-12345"
        self.token_patch = patch.object(brain, "ACCESS_TOKEN", self.test_token)
        self.token_source_patch = patch.object(brain, "TOKEN_SOURCE", "file")
        self.token_patch.start()
        self.token_source_patch.start()
        self.addCleanup(self.token_patch.stop)
        self.addCleanup(self.token_source_patch.stop)
        self.client = TestClient(brain.app)

    def test_token_persistence_creates_reuses_and_honors_env(self):
        with tempfile.TemporaryDirectory() as folder:
            token_path = Path(folder) / "nested" / "brain_token"

            token1, source1, path1 = brain.load_or_create_access_token(env_token="", token_file=token_path)
            self.assertEqual(source1, "generated")
            self.assertEqual(path1, token_path)
            self.assertTrue(len(token1) >= 32)
            if os.name == "posix":
                mode = stat.S_IMODE(token_path.stat().st_mode)
                self.assertEqual(mode, 0o600)

            token2, source2, path2 = brain.load_or_create_access_token(env_token="", token_file=token_path)
            self.assertEqual(source2, "file")
            self.assertEqual(path2, token_path)
            self.assertEqual(token2, token1)

            token_path.write_text("   \n", encoding="utf-8")
            token3, source3, _ = brain.load_or_create_access_token(env_token="", token_file=token_path)
            self.assertEqual(source3, "generated")
            self.assertTrue(len(token3) >= 32)

            token_env, source_env, path_env = brain.load_or_create_access_token(
                env_token="env-override-token",
                token_file=token_path,
            )
            self.assertEqual((token_env, source_env, path_env), ("env-override-token", "env", None))

    def test_startup_banner_never_exposes_token(self):
        banner = brain.format_startup_banner()
        self.assertNotIn(self.test_token, banner)
        self.assertIn("X-Nexora-Token", banner)
        self.assertIn("X-Annu-Token", banner)

    def test_auth_headers_primary_legacy_and_rejections(self):
        self.assertEqual(self.client.get("/agents").status_code, 401)
        self.assertEqual(
            self.client.get("/agents", headers={"X-Nexora-Token": "wrong"}).status_code,
            401,
        )
        # Invalid primary header must NOT fall back to a valid legacy header.
        self.assertEqual(
            self.client.get(
                "/agents",
                headers={"X-Nexora-Token": "wrong", "X-Annu-Token": self.test_token},
            ).status_code,
            401,
        )
        # Non-ASCII values passed to check_token must raise 401 instead of TypeError.
        with self.assertRaises(brain.HTTPException) as ctx:
            brain.check_token("तोकन", None)
        self.assertEqual(ctx.exception.status_code, 401)
        # Both primary and legacy headers work when valid.
        resp_primary = self.client.get("/agents", headers={"X-Nexora-Token": self.test_token})
        self.assertEqual(resp_primary.status_code, 200)
        resp_legacy = self.client.get("/agents", headers={"X-Annu-Token": self.test_token})
        self.assertEqual(resp_legacy.status_code, 200)
        self.assertEqual(
            set(resp_primary.json()["agents"]),
            {"nexora", "kai", "ryan", "maya", "angel", "riya"},
        )
        self.assertTrue(resp_primary.json()["local_only"])
        self.assertFalse(resp_primary.json()["paid_api_required"])

    def test_cors_allows_localhost_dev_and_both_token_headers(self):
        resp = self.client.options(
            "/health",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "X-Nexora-Token, X-Annu-Token",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.headers.get("access-control-allow-origin"), "http://localhost:5173")
        allow_headers = resp.headers.get("access-control-allow-headers", "").lower()
        self.assertIn("x-nexora-token", allow_headers)
        self.assertIn("x-annu-token", allow_headers)

    def test_health_connected_and_disconnected_redacts_secrets(self):
        class ConnectedClient:
            def __init__(self, *args, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

            async def get(self, url):
                return _FakeAsyncResponse(200, {"models": [{"name": brain.OLLAMA_MODEL}]})

        with patch.object(brain.httpx, "AsyncClient", ConnectedClient):
            resp = self.client.get("/health", headers={"X-Nexora-Token": self.test_token})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["ok"])
        self.assertTrue(data["model_available"])
        self.assertEqual(data["auth_header"], "X-Nexora-Token")
        self.assertTrue(data["legacy_auth_header_accepted"])
        self.assertNotIn(self.test_token, json.dumps(data))

        class FailingClient(ConnectedClient):
            async def get(self, url):
                raise httpx.ConnectError(f"failed with token {brain.ACCESS_TOKEN}")

        with patch.object(brain.httpx, "AsyncClient", FailingClient):
            resp_fail = self.client.get("/health", headers={"X-Annu-Token": self.test_token})
        self.assertEqual(resp_fail.status_code, 200)
        fail_data = resp_fail.json()
        self.assertFalse(fail_data["ok"])
        self.assertNotIn(self.test_token, json.dumps(fail_data))
        self.assertIn("[REDACTED]", fail_data["error"])

    def test_chat_validation_errors(self):
        headers = {"X-Nexora-Token": self.test_token}
        resp_empty = self.client.post("/chat", json={"message": "   "}, headers=headers)
        self.assertEqual(resp_empty.status_code, 400)
        resp_bad_json = self.client.post(
            "/chat",
            content="{not json",
            headers={**headers, "Content-Type": "application/json"},
        )
        self.assertEqual(resp_bad_json.status_code, 400)
        resp_list = self.client.post("/chat", json=["not", "an", "object"], headers=headers)
        self.assertEqual(resp_list.status_code, 400)

    def test_chat_tool_loop_preserves_history_memory_and_num_ctx(self):
        seen_payloads: list[dict] = []
        responses = [
            _FakeAsyncResponse(200, {
                "message": {
                    "role": "assistant",
                    "tool_calls": [
                        {"function": {"name": "calculator", "arguments": {"expression": "6 * 7"}}},
                    ],
                },
            }),
            _FakeAsyncResponse(200, {"message": {"role": "assistant", "content": "The answer is 42."}}),
        ]

        class ToolClient:
            def __init__(self, *args, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

            async def post(self, url, json):
                seen_payloads.append(json)
                return responses.pop(0)

        history = [{"who": "user", "text": f"msg-{i}"} for i in range(15)]
        with patch.object(brain.httpx, "AsyncClient", ToolClient):
            resp = self.client.post(
                "/chat",
                json={
                    "message": "What is 6 times 7?",
                    "companion": "nexora",
                    "history": history,
                    "memory": ["Prefers Hinglish study help"],
                },
                headers={"X-Nexora-Token": self.test_token},
            )
        self.assertEqual(resp.status_code, 200)
        events = _parse_ndjson(resp.text)
        self.assertEqual(events[-1], {"type": "done", "reply": "The answer is 42."})
        self.assertEqual(seen_payloads[0]["options"]["num_ctx"], brain.OLLAMA_NUM_CTX)
        self.assertEqual(seen_payloads[1]["options"]["num_ctx"], brain.OLLAMA_NUM_CTX)
        # Verify all 15 history entries and memory note were forwarded without truncation.
        sent_contents = [m.get("content", "") for m in seen_payloads[0]["messages"]]
        self.assertIn("Prefers Hinglish study help", sent_contents[0])
        for i in range(15):
            self.assertIn(f"msg-{i}", sent_contents)

    def test_chat_falls_back_to_streaming_when_tools_rejected(self):
        seen_stream_payloads: list[dict] = []

        class FallbackClient:
            def __init__(self, *args, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

            async def post(self, url, json):
                return _FakeAsyncResponse(400, text="model does not support tools")

            def stream(self, method, url, json):
                seen_stream_payloads.append(json)
                return _FakeStreamContext(_FakeAsyncResponse(
                    200,
                    lines=[
                        json_dumps({"message": {"content": "Hello "}, "done": False}),
                        json_dumps({"message": {"content": "NEXORA!"}, "done": True}),
                    ],
                ))

        json_dumps = json.dumps
        with patch.object(brain.httpx, "AsyncClient", FallbackClient):
            resp = self.client.post(
                "/chat",
                json={"message": "Hi"},
                headers={"X-Annu-Token": self.test_token},
            )
        self.assertEqual(resp.status_code, 200)
        events = _parse_ndjson(resp.text)
        self.assertEqual(events[-1], {"type": "done", "reply": "Hello NEXORA!"})
        self.assertEqual(seen_stream_payloads[0]["options"]["num_ctx"], brain.OLLAMA_NUM_CTX)

    def test_chat_synthesis_pass_includes_num_ctx(self):
        seen_payloads: list[dict] = []
        tool_call_resp = {
            "message": {
                "role": "assistant",
                "tool_calls": [{"function": {"name": "calculator", "arguments": {"expression": "1+1"}}}],
            }
        }
        # Four iterations returning tool calls forces the post-loop synthesis call.
        responses = [_FakeAsyncResponse(200, tool_call_resp) for _ in range(4)] + [
            _FakeAsyncResponse(200, {"message": {"content": "Synthesized answer"}})
        ]

        class SynthClient:
            def __init__(self, *args, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

            async def post(self, url, json):
                seen_payloads.append(json)
                return responses.pop(0)

        with patch.object(brain.httpx, "AsyncClient", SynthClient):
            resp = self.client.post(
                "/chat",
                json={"message": "calc"},
                headers={"X-Nexora-Token": self.test_token},
            )
        self.assertEqual(resp.status_code, 200)
        events = _parse_ndjson(resp.text)
        self.assertEqual(events[-1], {"type": "done", "reply": "Synthesized answer"})
        self.assertEqual(len(seen_payloads), 5)
        self.assertEqual(seen_payloads[-1]["options"]["num_ctx"], brain.OLLAMA_NUM_CTX)

    def test_chat_redacts_token_in_upstream_error(self):
        class ErrClient:
            def __init__(self, *args, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

            async def post(self, url, json):
                return _FakeAsyncResponse(500, text=f"leak {brain.ACCESS_TOKEN}")

        with patch.object(brain.httpx, "AsyncClient", ErrClient):
            resp = self.client.post(
                "/chat",
                json={"message": "hi"},
                headers={"X-Nexora-Token": self.test_token},
            )
        self.assertEqual(resp.status_code, 200)
        self.assertNotIn(self.test_token, resp.text)
        self.assertIn("[REDACTED]", resp.text)

    def test_tts_validation_missing_dependency_and_mocked_success(self):
        headers = {"X-Nexora-Token": self.test_token}
        self.assertEqual(self.client.post("/tts", json={"text": ""}, headers=headers).status_code, 400)
        self.assertEqual(self.client.post("/tts", json={"text": "a" * 5001}, headers=headers).status_code, 413)

        with patch.object(brain, "edge_tts", None):
            resp_503 = self.client.post("/tts", json={"text": "Hello"}, headers=headers)
        self.assertEqual(resp_503.status_code, 503)
        self.assertIn("requirements-tts-optional.txt", resp_503.json()["detail"])

        captured = {}

        class FakeCommunicate:
            def __init__(self, text, voice, rate, pitch):
                captured["voice"] = voice
                captured["text"] = text

            async def stream(self):
                yield {"type": "audio", "data": b"FAKE-MP3"}

        class FakeEdgeTTS:
            Communicate = FakeCommunicate

        with patch.object(brain, "edge_tts", FakeEdgeTTS):
            resp_en = self.client.post("/tts", json={"text": "Hello dost", "companion": "kai"}, headers=headers)
            self.assertEqual(resp_en.status_code, 200)
            self.assertEqual(resp_en.content, b"FAKE-MP3")
            self.assertEqual(resp_en.headers.get("x-voice-provider"), "edge-tts-free")
            self.assertEqual(captured["voice"], "en-IN-PrabhatNeural")

            resp_hi = self.client.post("/tts", json={"text": "नमस्ते दोस्त", "companion": "riya"}, headers=headers)
            self.assertEqual(resp_hi.status_code, 200)
            self.assertEqual(captured["voice"], "hi-IN-SwaraNeural")


if __name__ == "__main__":
    unittest.main()
