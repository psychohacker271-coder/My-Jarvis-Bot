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

    def test_media_discovery_rejects_folder_outside_user_profile(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from maya_media import discover_media_files
        with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as outside:
            with patch("maya_media.Path.home", return_value=Path(home)):
                with self.assertRaises(PermissionError):
                    discover_media_files(roots=[outside])


if __name__ == "__main__":
    unittest.main()
