import unittest

from nexora_agents import AGENTS, tool_schemas, _calculator


class AgentRuntimeTests(unittest.TestCase):
    def test_all_six_agents_are_registered(self):
        self.assertEqual(
            set(AGENTS),
            {"nexora", "kai", "ryan", "maya", "angel", "riya"},
        )

    def test_central_agent_can_consult_specialists(self):
        names = {item["function"]["name"] for item in tool_schemas("nexora")}
        self.assertIn("consult_agent", names)
        self.assertIn("calculator", names)

    def test_companions_have_role_appropriate_tool_access(self):
        self.assertNotIn(
            "consult_agent",
            {item["function"]["name"] for item in tool_schemas("maya")},
        )
        self.assertIn(
            "get_local_model_status",
            {item["function"]["name"] for item in tool_schemas("ryan")},
        )

    def test_maya_has_local_video_tools_only(self):
        maya_names = {item["function"]["name"] for item in tool_schemas("maya")}
        kai_names = {item["function"]["name"] for item in tool_schemas("kai")}
        self.assertIn("discover_media_files", maya_names)
        self.assertIn("inspect_video", maya_names)
        self.assertIn("render_vertical_short", maya_names)
        self.assertNotIn("render_vertical_short", kai_names)

    def test_safe_calculator(self):
        self.assertEqual(_calculator("(12 + 8) * 3"), "60")
        self.assertEqual(_calculator("2 ** 5"), "32")

    def test_calculator_rejects_code(self):
        with self.assertRaises((ValueError, SyntaxError)):
            _calculator("__import__('os').system('echo unsafe')")


class MayaMediaTests(unittest.TestCase):
    def test_maya_media_tools_are_not_exposed_to_other_agents(self):
        from nexora_agents import tool_schemas
        ryan = {item["function"]["name"] for item in tool_schemas("ryan")}
        kai = {item["function"]["name"] for item in tool_schemas("kai")}
        self.assertNotIn("inspect_video", ryan)
        self.assertNotIn("render_vertical_short", kai)

    def test_inspect_video_rejects_missing_file_before_calling_ffprobe(self):
        from maya_media import inspect_video
        with self.assertRaises(FileNotFoundError):
            inspect_video("/definitely/not/a/real/nexora-video.mp4")

    def test_render_refuses_to_overwrite_existing_output(self):
        import tempfile
        from pathlib import Path
        from maya_media import render_vertical_short
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.mp4"
            target = Path(folder) / "already-there.mp4"
            source.write_bytes(b"source")
            target.write_bytes(b"keep-me")
            with self.assertRaises(FileExistsError):
                render_vertical_short(str(source), str(target))
            self.assertEqual(target.read_bytes(), b"keep-me")

    def test_render_refuses_same_input_and_output_path(self):
        import tempfile
        from pathlib import Path
        from maya_media import render_vertical_short
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.mp4"
            source.write_bytes(b"source")
            with self.assertRaises(ValueError):
                render_vertical_short(str(source), str(source))


    def test_maya_has_cinematic_audio_mixing_tool(self):
        maya_names = {item["function"]["name"] for item in tool_schemas("maya")}
        angel_names = {item["function"]["name"] for item in tool_schemas("angel")}
        self.assertIn("render_cinematic_short", maya_names)
        self.assertNotIn("render_cinematic_short", angel_names)

    def test_cinematic_renderer_rejects_invalid_volume(self):
        from maya_media import render_cinematic_short
        with self.assertRaises(ValueError):
            render_cinematic_short(
                "/missing/source.mp4", "/missing/output.mp4", music_volume=3
            )

    def test_cinematic_renderer_rejects_missing_source(self):
        from maya_media import render_cinematic_short
        with self.assertRaises(FileNotFoundError):
            render_cinematic_short(
                "/definitely/not/a/real/nexora-video.mp4",
                "/tmp/nexora-output.mp4",
            )


    def test_media_discovery_finds_only_matching_user_media(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from maya_media import discover_media_files
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            downloads = home / "Downloads"
            downloads.mkdir()
            (downloads / "FreeFire_match.mp4").write_bytes(b"video")
            (downloads / "notes.txt").write_text("not media")
            hidden = downloads / ".private"
            hidden.mkdir()
            (hidden / "secret.mp4").write_bytes(b"hidden")
            with patch("maya_media.Path.home", return_value=home):
                result = discover_media_files("FreeFire", [str(downloads)])
            self.assertEqual(result["count"], 1)
            self.assertEqual(result["files"][0]["name"], "FreeFire_match.mp4")

    def test_media_discovery_rejects_filesystem_root(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from maya_media import discover_media_files
        with tempfile.TemporaryDirectory() as home:
            with patch("maya_media.Path.home", return_value=Path(home)):
                with self.assertRaises(PermissionError):
                    discover_media_files(roots=[str(Path(home).anchor)])

    def test_media_discovery_allows_explicit_folder_outside_home(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from maya_media import discover_media_files
        with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as external:
            clip = Path(external) / "clip.mp4"
            clip.write_bytes(b"video")
            with patch("maya_media.Path.home", return_value=Path(home)):
                result = discover_media_files(roots=[external])
            self.assertEqual(result["count"], 1)
            self.assertEqual(result["files"][0]["name"], "clip.mp4")

    def test_media_discovery_rejects_bool_bounds(self):
        from maya_media import discover_media_files
        with self.assertRaises(ValueError):
            discover_media_files(max_results=True)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            discover_media_files(max_scan=False)  # type: ignore[arg-type]

    def test_cinematic_renderer_rejects_bool_volume(self):
        from maya_media import render_cinematic_short
        with self.assertRaises(ValueError):
            render_cinematic_short("/missing/source.mp4", "/missing/output.mp4", music_volume=True)

    def test_discover_media_schema_matches_outside_home_behavior(self):
        schemas = {item["function"]["name"]: item["function"] for item in tool_schemas("maya")}
        description = schemas["discover_media_files"]["description"]
        self.assertNotIn("inside the user's home directory", description)
        self.assertIn("outside", description.lower().replace("elsewhere", "outside"))


class AsyncAgentExecutionTests(unittest.IsolatedAsyncioTestCase):
    async def test_maya_media_tool_runs_without_blocking_event_loop(self):
        import asyncio
        import time
        from unittest.mock import patch
        from nexora_agents import execute_tool

        def slow_inspect(path: str):
            time.sleep(0.18)
            return {"input": path, "duration_seconds": 1.0, "size_bytes": 100, "streams": []}

        tick_finished = False

        async def fast_task():
            nonlocal tick_finished
            await asyncio.sleep(0.02)
            tick_finished = True

        with patch("nexora_agents.inspect_video", side_effect=slow_inspect):
            slow = asyncio.create_task(
                execute_tool(
                    "inspect_video",
                    {"input_path": "clip.mp4"},
                    agent_id="maya",
                    client=None,  # type: ignore[arg-type]
                    ollama_url="http://127.0.0.1:11434",
                    model="test",
                )
            )
            fast = asyncio.create_task(fast_task())
            await fast
            self.assertTrue(tick_finished)
            self.assertFalse(slow.done(), "Sync media call should run in a worker thread")
            result = await slow
            self.assertIn("clip.mp4", result)

    async def test_execute_tool_rejects_bool_max_results(self):
        from nexora_agents import execute_tool
        with self.assertRaises(ValueError):
            await execute_tool(
                "discover_media_files",
                {"max_results": True},
                agent_id="maya",
                client=None,  # type: ignore[arg-type]
                ollama_url="http://127.0.0.1:11434",
                model="test",
            )

    async def test_execute_tool_rejects_bool_volume(self):
        from nexora_agents import execute_tool
        with self.assertRaises(ValueError):
            await execute_tool(
                "render_cinematic_short",
                {"input_path": "a.mp4", "output_path": "b.mp4", "music_volume": True},
                agent_id="maya",
                client=None,  # type: ignore[arg-type]
                ollama_url="http://127.0.0.1:11434",
                model="test",
            )

    async def test_consult_agent_forwards_num_ctx_and_enforces_limit(self):
        from nexora_agents import execute_tool

        captured_payloads = []

        class FakeResponse:
            def raise_for_status(self):
                return None

            def json(self):
                return {"message": {"content": "specialist reply"}}

        class FakeClient:
            async def post(self, url, json):
                captured_payloads.append((url, json))
                return FakeResponse()

        output = await execute_tool(
            "consult_agent",
            {"agent_id": "ryan", "task": "Explain async/await"},
            agent_id="nexora",
            client=FakeClient(),  # type: ignore[arg-type]
            ollama_url="http://127.0.0.1:11434",
            model="test-model",
            max_delegations=2,
            delegation_count=0,
            num_ctx=16384,
        )
        self.assertIn("specialist reply", output)
        self.assertEqual(captured_payloads[0][1]["options"]["num_ctx"], 16384)

        with self.assertRaises(ValueError):
            await execute_tool(
                "consult_agent",
                {"agent_id": "kai", "task": "One too many"},
                agent_id="nexora",
                client=FakeClient(),  # type: ignore[arg-type]
                ollama_url="http://127.0.0.1:11434",
                model="test-model",
                max_delegations=2,
                delegation_count=2,
                num_ctx=16384,
            )


class DependencyPolicyTests(unittest.TestCase):
    def test_core_requirements_have_no_online_or_paid_ai_deps(self):
        from pathlib import Path
        root = Path(__file__).resolve().parent.parent
        core_text = (root / "requirements-local-brain.txt").read_text(encoding="utf-8").lower()
        packages = [
            line.strip()
            for line in core_text.splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        forbidden = (
            "edge-tts",
            "openai",
            "anthropic",
            "google-generativeai",
            "google-genai",
            "cohere",
            "elevenlabs",
        )
        for pkg in packages:
            for banned in forbidden:
                self.assertNotIn(banned, pkg, f"Core requirements must not include {banned}")

        optional_text = (root / "requirements-tts-optional.txt").read_text(encoding="utf-8").lower()
        self.assertIn("edge-tts", optional_text)


if __name__ == "__main__":
    unittest.main()
