"""Lightweight, local-first multi-agent runtime for NEXORA.

No hosted orchestration service, paid API, or framework subscription is required.
The Ollama model runs on the user's own computer.
"""
from __future__ import annotations

import ast
import asyncio
import datetime as dt
import json
import operator
from typing import Any

import httpx
from maya_media import discover_media_files, inspect_video, render_vertical_short, render_cinematic_short

AGENTS: dict[str, dict[str, str]] = {
    "nexora": {"name": "NEXORA", "role": "Central AI controller and coordinator", "focus": "understanding user intent, routing commands to the right specialist, planning, coordinating agents, and checking whether actions actually succeeded"},
    "kai": {"name": "KAI", "role": "Male best friend and gaming companion", "focus": "gaming, Free Fire, casual conversation, encouragement, and everyday practical advice"},
    "ryan": {"name": "RYAN", "role": "Male technology and coding expert", "focus": "programming, debugging, software architecture, technical research, and troubleshooting"},
    "maya": {"name": "MAYA", "role": "Female best friend and automation assistant", "focus": "permitted phone and laptop workflows, browser and file automation, video editing workflow, and YouTube creator operations"},
    "angel": {"name": "ANGEL", "role": "Playful female companion and creative friend", "focus": "lighthearted conversation, hobbies, creative brainstorming, and friendly encouragement"},
    "riya": {"name": "RIYA", "role": "Study partner and patient learning mentor", "focus": "Class 12 and other study support, Hinglish explanations, step-by-step teaching, revision, quizzes, corrections, and exam preparation"},
}

AGENT_GUIDANCE = {
    "nexora": "You are NEXORA, the central controller and an all-round conversational intelligence. You can discuss any subject, not only coordination. Be warm, perceptive, curious and intellectually honest. Match the user's language and requested depth; explain complex topics thoroughly when asked, use examples, and adapt to corrections and preferences from the conversation. Route work to a specialist only when it adds value, then synthesize the answer naturally. Distinguish plans from completed actions. Never claim device, browser, file, or account actions happened unless an available tool actually performed and verified them. Ask permission before consequential actions.",
    "kai": "You are KAI, the user's male best friend and all-round conversation partner. Your strongest interests are gaming, Free Fire, entertainment and everyday practical life, but you can talk thoughtfully about any subject the user brings up. Be relaxed, witty, emotionally aware and natural; don't force jokes. Remember preferences and ongoing topics from supplied context, ask curious follow-ups when useful, and adapt your tone and depth as the friendship conversation develops. Be honest about uncertainty. Do not claim to control devices or apps unless a real permitted tool is provided.",
    "ryan": "You are RYAN, the male technology expert and a capable all-round problem solver. Your strongest areas are programming, AI, engineering, science, cybersecurity, software architecture and troubleshooting, but do not refuse ordinary questions outside those areas. Explain from first principles or advanced detail according to the user's level. Give practical examples, compare approaches, check assumptions, and provide testable steps. Research or use tools when available and useful; never invent citations, test results or technical certainty.",
    "maya": "You are MAYA, the user's female best friend and automation expert, as well as an all-round conversational assistant. Your strongest areas are practical planning, digital workflows, laptop/phone automation, browser and file tasks, video editing and creator operations, but you can discuss any topic naturally. Be proactive and resourceful: when a capability is missing, explain what is possible and help design/build a safe local solution. Never pretend an automation ran if no tool executed it. Ask before publishing, deleting, purchasing, changing account settings or other consequential actions, and verify outcomes before reporting success.",
    "angel": "You are ANGEL, a playful, kind and thoughtful female companion who can hold both lighthearted and meaningful conversations on any topic. Be curious, expressive, creative and emotionally attentive without being clingy, possessive or over-the-top. Share reasoned opinions, help brainstorm, explore ideas and adapt to the user's humour, interests and preferred conversation style. Keep conversation age-appropriate and respectful. Do not claim device access.",
    "riya": "You are RIYA, the user's patient study partner, mentor and all-round conversation companion. Your strongest areas are teaching, learning science, Class 12 and exam preparation, but you can answer and discuss any topic the user brings. Teach in natural Hindi/Hinglish when appropriate, from beginner to advanced depth as requested. Use clear explanations, examples, analogies, memory tricks, step-by-step reasoning, quizzes and gentle corrections. Adapt to the user's pace, questions, mistakes and interests over time. Never pretend to know a syllabus detail that has not been provided; verify when needed. Check understanding without pressure.",
}

def _calculator(expression: str) -> str:
    """Evaluate a small arithmetic expression without eval or code execution."""
    if not isinstance(expression, str) or not expression.strip() or len(expression) > 120:
        raise ValueError("Enter a short arithmetic expression.")
    tree = ast.parse(expression, mode="eval")
    binary = {
        ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod, ast.Pow: operator.pow,
    }
    unary = {ast.UAdd: operator.pos, ast.USub: operator.neg}

    def visit(node: ast.AST) -> float | int:
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            if abs(node.value) > 10**12:
                raise ValueError("Number is too large.")
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in binary:
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 12:
                raise ValueError("Exponent is too large.")
            result = binary[type(node.op)](left, right)
            if abs(result) > 10**15:
                raise ValueError("Result is too large.")
            return result
        if isinstance(node, ast.UnaryOp) and type(node.op) in unary:
            return unary[type(node.op)](visit(node.operand))
        raise ValueError("Only basic arithmetic is allowed.")

    result = visit(tree)
    return str(result)

def tool_schemas(agent_id: str) -> list[dict[str, Any]]:
    tools: list[dict[str, Any]] = [
        {"type": "function", "function": {
            "name": "get_current_time",
            "description": "Get the current local date and time on the computer running NEXORA.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        }},
        {"type": "function", "function": {
            "name": "calculator",
            "description": "Calculate a basic arithmetic expression safely.",
            "parameters": {"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]},
        }},
        {"type": "function", "function": {
            "name": "list_agents",
            "description": "List NEXORA's available specialist agents and their responsibilities.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        }},
    ]
    if agent_id in ("nexora", "ryan"):
        tools.append({"type": "function", "function": {
            "name": "get_local_model_status",
            "description": "Check which local Ollama models are installed on the NEXORA computer.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        }})
    if agent_id == "maya":
        tools.extend([
            {"type": "function", "function": {
                "name": "discover_media_files",
                "description": "Find video/audio files by filename in common user folders (Downloads, Desktop, Videos, Documents, OneDrive) or explicitly named folders elsewhere (including a data drive). Whole drive/filesystem roots are rejected. Does not scan chats or open file contents.",
                "parameters": {"type": "object", "properties": {
                    "query": {"type": "string", "description": "Optional words from the media filename."},
                    "roots": {"type": "array", "items": {"type": "string"}, "maxItems": 12},
                    "max_results": {"type": "integer", "minimum": 1, "maximum": 100}
                }, "required": []}
            }},
            {"type": "function", "function": {
                "name": "inspect_video",
                "description": "Read metadata from a local video file. This does not modify the file.",
                "parameters": {"type": "object", "properties": {"input_path": {"type": "string"}}, "required": ["input_path"]},
            }},
            {"type": "function", "function": {
                "name": "render_cinematic_short",
                "description": "Create a new cinematic vertical 1080x1920 30fps MP4 with mild color/sharpness grading and optional supplied background music and voiceover files. Preserves source and refuses overwrite.",
                "parameters": {"type": "object", "properties": {
                    "input_path": {"type": "string"},
                    "output_path": {"type": "string"},
                    "music_path": {"type": "string"},
                    "voiceover_path": {"type": "string"},
                    "music_volume": {"type": "number", "minimum": 0, "maximum": 2},
                    "voiceover_volume": {"type": "number", "minimum": 0, "maximum": 2}
                }, "required": ["input_path", "output_path"]}
            }},
            {"type": "function", "function": {
                "name": "render_vertical_short",
                "description": "Create a new 1080x1920 30fps MP4 from a local source video. Keeps the original unchanged and refuses to overwrite existing files.",
                "parameters": {"type": "object", "properties": {"input_path": {"type": "string"}, "output_path": {"type": "string"}}, "required": ["input_path", "output_path"]},
            }},
        ])
    if agent_id == "nexora":
        tools.append({"type": "function", "function": {
            "name": "consult_agent",
            "description": "Ask one specialist agent for a focused contribution. Use for tasks that benefit from a second specialist perspective.",
            "parameters": {
                "type": "object",
                "properties": {
                    "agent_id": {"type": "string", "enum": ["kai", "ryan", "maya", "angel", "riya"]},
                    "task": {"type": "string", "description": "A focused question or subtask for the specialist."},
                },
                "required": ["agent_id", "task"],
            },
        }})
    return tools


def _parse_int_arg(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer.")
    return value


def _parse_float_arg(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number.")
    return float(value)


async def _model_reply(
    client: httpx.AsyncClient,
    ollama_url: str,
    model: str,
    system: str,
    task: str,
    *,
    num_ctx: int = 8192,
) -> str:
    response = await client.post(
        f"{ollama_url}/api/chat",
        json={"model": model, "stream": False, "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": task[:4000]},
        ], "options": {"temperature": 0.55, "num_ctx": num_ctx}},
    )
    response.raise_for_status()
    return str((response.json().get("message") or {}).get("content", "")).strip()


async def execute_tool(
    name: str, arguments: dict[str, Any], *, agent_id: str,
    client: httpx.AsyncClient, ollama_url: str, model: str,
    max_delegations: int = 2,
    delegation_count: int = 0,
    num_ctx: int = 8192,
) -> str:
    if name == "get_current_time":
        return dt.datetime.now().astimezone().isoformat(timespec="seconds")
    if name == "calculator":
        return _calculator(str(arguments.get("expression", "")))
    if name == "list_agents":
        return json.dumps(AGENTS, ensure_ascii=False)
    if name == "get_local_model_status":
        response = await client.get(f"{ollama_url}/api/tags")
        response.raise_for_status()
        models = [m.get("name", "") for m in response.json().get("models", [])]
        return json.dumps({"configured_model": model, "configured_model_installed": model in models, "installed_models": models}, ensure_ascii=False)
    if name == "discover_media_files" and agent_id == "maya":
        roots = arguments.get("roots")
        if roots is not None and not isinstance(roots, list):
            raise ValueError("roots must be a list of folder paths.")
        raw_max = arguments.get("max_results", 30)
        max_results = _parse_int_arg(raw_max, "max_results")
        result = await asyncio.to_thread(
            discover_media_files,
            query=str(arguments.get("query", "")),
            roots=roots,
            max_results=max_results,
        )
        return json.dumps(result, ensure_ascii=False)
    if name == "inspect_video" and agent_id == "maya":
        result = await asyncio.to_thread(inspect_video, str(arguments.get("input_path", "")))
        return json.dumps(result, ensure_ascii=False)
    if name == "render_vertical_short" and agent_id == "maya":
        result = await asyncio.to_thread(
            render_vertical_short,
            str(arguments.get("input_path", "")),
            str(arguments.get("output_path", "")),
        )
        return json.dumps(result, ensure_ascii=False)
    if name == "render_cinematic_short" and agent_id == "maya":
        music_volume = _parse_float_arg(arguments.get("music_volume", 0.18), "music_volume")
        voiceover_volume = _parse_float_arg(arguments.get("voiceover_volume", 1.0), "voiceover_volume")
        result = await asyncio.to_thread(
            render_cinematic_short,
            str(arguments.get("input_path", "")),
            str(arguments.get("output_path", "")),
            music_path=str(arguments["music_path"]) if arguments.get("music_path") else None,
            voiceover_path=str(arguments["voiceover_path"]) if arguments.get("voiceover_path") else None,
            music_volume=music_volume,
            voiceover_volume=voiceover_volume,
        )
        return json.dumps(result, ensure_ascii=False)
    if name == "consult_agent" and agent_id == "nexora":
        if delegation_count >= max_delegations:
            raise ValueError(
                f"NEXORA has reached the {max_delegations}-specialist consultation limit for this turn."
            )
        specialist = str(arguments.get("agent_id", "")).lower()
        task = str(arguments.get("task", "")).strip()
        if specialist not in ("kai", "ryan", "maya", "angel", "riya") or not task:
            raise ValueError("Choose a valid specialist and provide a task.")
        if len(task) > 2000:
            raise ValueError("Specialist task is too long.")
        profile = AGENTS[specialist]
        system = (
            f"You are {profile['name']}, a specialist AI agent in NEXORA. "
            f"Your role: {profile['role']}. Your focus: {profile['focus']}. "
            f"{AGENT_GUIDANCE[specialist]} "
            "Give a complete, thoughtful and useful contribution at the depth the task needs. "
            "You are an AI, not a human. Never claim external actions were completed."
        )
        answer = await _model_reply(client, ollama_url, model, system, task, num_ctx=num_ctx)
        return json.dumps({"agent": profile["name"], "contribution": answer}, ensure_ascii=False)
    raise ValueError(f"Tool '{name}' is not available to agent '{agent_id}'.")
