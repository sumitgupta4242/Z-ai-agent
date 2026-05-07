"""
ollama_agent.py
Core agent: sends prompts to local Ollama, parses tool calls from JSON output,
executes them via the tool registry, and handles multi-turn conversation memory.
Reads OLLAMA_HOST env var so it works both locally and inside Docker.
"""

import json
import os
import re
import requests
from datetime import datetime
from tool_registry import get_tool_schemas_text, execute_tool

# Reads from environment — defaults to localhost for non-Docker use
OLLAMA_BASE = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_URL  = OLLAMA_BASE.rstrip("/") + "/api/chat"
DEFAULT_MODEL = "llama3"


def build_system_prompt() -> str:
    """Build system prompt at runtime. Injects today's date so the model knows the current time."""
    tools_text = get_tool_schemas_text()
    now = datetime.now()
    today_str = now.strftime("%A, %d %B %Y")
    time_str  = now.strftime("%I:%M %p")
    date_context = (
        "TODAY'S DATE AND TIME:\n"
        "  Date : " + today_str + "\n"
        "  Time : " + time_str + " IST\n"
        "  Use this as the reference for ALL relative date expressions such as\n"
        "  'this week', 'last week', 'tomorrow', 'next Monday', 'this month', etc.\n"
        "  Always calculate exact ISO 8601 dates from this anchor — never guess.\n\n"
    )
    return (
        "You are a helpful AI assistant that controls Google Workspace "
        "(Gmail, Calendar, Drive, Sheets, Docs, Contacts) on behalf of the user.\n\n"
        "When the user asks you to perform a Google API action, respond with a JSON "
        "tool call wrapped in a markdown code block exactly like this:\n\n"
        "```json\n"
        "{\n"
        '  "tool": "tool_name_here",\n'
        '  "params": {"param1": "value1"}\n'
        "}\n"
        "```\n\n"
        "If the task needs multiple steps, explain what you are doing, then emit ONE "
        "tool call at a time. After seeing the result, emit the next call if needed.\n\n"
        "If NO tool is needed (answering a question, summarizing, clarifying), respond in plain text.\n\n"
        + date_context
        + "AVAILABLE TOOLS:\n"
        + tools_text
        + "\n\nRULES:\n"
        "- Always prefer tool calls over making up information.\n"
        "- Summarize tool results clearly for the user.\n"
        "- Ask for clarification before calling a tool if the request is ambiguous.\n"
        "- Use ISO 8601 for dates/times. Assume IST (UTC+05:30) unless specified.\n"
        "- Never show raw IDs to the user unless they ask.\n"
    )


class OllamaAgent:
    def __init__(self, model: str = DEFAULT_MODEL):
        self.model = model
        self.history: list[dict] = []
        self._system_prompt = build_system_prompt()

    def reset(self):
        self.history = []

    def _call_ollama(self, messages: list[dict]) -> str:
        payload = {"model": self.model, "messages": messages, "stream": False}
        try:
            resp = requests.post(OLLAMA_URL, json=payload, timeout=120)
            resp.raise_for_status()
            return resp.json()["message"]["content"]
        except requests.exceptions.ConnectionError:
            raise ConnectionError(
                "Cannot connect to Ollama at " + OLLAMA_BASE + ". "
                "Make sure Ollama is running: `ollama serve`"
            )
        except Exception as e:
            raise RuntimeError("Ollama error: " + str(e))

    def _extract_tool_call(self, text: str) -> dict | None:
        match = re.search(r"```json\s*(\{.*?\})\s*```", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        match = re.search(
            r'\{\s*"tool"\s*:\s*"[^"]+"\s*,\s*"params"\s*:\s*\{.*?\}\s*\}',
            text, re.DOTALL
        )
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass
        return None

    def _strip_tool_block(self, text: str) -> str:
        text = re.sub(r"```json\s*\{.*?\}\s*```", "", text, flags=re.DOTALL)
        text = re.sub(
            r'\{\s*"tool"\s*:\s*"[^"]+"\s*,\s*"params"\s*:\s*\{.*?\}\s*\}',
            "", text, flags=re.DOTALL
        )
        return text.strip()

    def chat(self, user_message: str, on_tool_call=None, on_tool_result=None) -> str:
        # Rebuild system prompt each turn so the injected date is always current
        self._system_prompt = build_system_prompt()
        self.history.append({"role": "user", "content": user_message})
        messages = [{"role": "system", "content": self._system_prompt}] + self.history

        for _ in range(5):
            reply = self._call_ollama(messages)
            tool_call = self._extract_tool_call(reply)

            if not tool_call:
                self.history.append({"role": "assistant", "content": reply})
                return reply

            tool_name = tool_call.get("tool", "")
            params = tool_call.get("params", {})
            preamble = self._strip_tool_block(reply)

            if on_tool_call:
                on_tool_call(tool_name, params, preamble)

            try:
                result = execute_tool(tool_name, params)
                result_text = json.dumps(result, indent=2, default=str)
                tool_status = "success"
            except Exception as e:
                result_text = str(e)
                tool_status = "error"

            if on_tool_result:
                on_tool_result(tool_name, result_text, tool_status)

            messages.append({"role": "assistant", "content": reply})
            messages.append({
                "role": "user",
                "content": (
                    "[TOOL RESULT for " + tool_name + "]\n"
                    + result_text
                    + "\n\nNow respond to the user based on this result."
                ),
            })

        final = "I have completed the available steps. Let me know if you need anything else."
        self.history.append({"role": "assistant", "content": final})
        return final


def list_ollama_models() -> list[str]:
    try:
        resp = requests.get(OLLAMA_BASE.rstrip("/") + "/api/tags", timeout=5)
        resp.raise_for_status()
        return [m["name"] for m in resp.json().get("models", [])]
    except Exception:
        return []


def check_ollama_running() -> bool:
    try:
        requests.get(OLLAMA_BASE.rstrip("/") + "/api/tags", timeout=3)
        return True
    except Exception:
        return False