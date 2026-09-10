"""
app/agent.py

The LLM-driven planning loop. Takes an already-launched Playwright `page`
(already navigated to the job's starting URL) plus the job's natural-
language `goal`, and drives the page step by step using Groq function
calling + the tools defined in tools.py.

Returns the same shape automation.run_job() already returns, so routes.py's
worker() needs no changes:

    {
        "status": "COMPLETED" | "FAILED",
        "result": {...} | None,
        "logs": [...],
        "screenshot_path": str | None,
    }
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any

from groq import AsyncGroq
from playwright.async_api import Page

from .tools import TOOL_SCHEMAS, execute_tool
from .websocket_manager import manager

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
MAX_STEPS = int(os.getenv("AGENT_MAX_STEPS", "12"))

client = AsyncGroq(api_key=GROQ_API_KEY)

SYSTEM_PROMPT = """You are a browser automation agent. You are given a goal \
and control of a web browser through tools.

Rules:
- After every navigation (goto, or a click that loads a new page), call \
get_page_content before doing anything else — it's the only way you can \
see the page, and it gives you exact selectors to use.
- Use the selectors returned by get_page_content exactly as given; don't \
guess your own.
- Take one action at a time so you can react to what actually happens.
- If a tool call fails or a selector doesn't work, try get_page_content \
again to re-check the page, then try a different approach — don't repeat \
the same failing call.
- Never answer from the PAGE TEXT summary alone — it's a truncated, rough \
snapshot for orientation only. When the goal asks you to report specific \
content (a paragraph, a price, a title, a name), call extract_text with a \
precise selector for that exact element and use its returned value as \
your answer. If you don't have a precise-enough selector yet, narrow in \
with get_page_content / extract_text on a container first rather than \
quoting the rough page summary.
- Before calling finish, check that what you found actually answers the \
goal — e.g. if you searched for something and landed on a disambiguation \
page, a redirect, or an unrelated page, that is not your answer; navigate \
further to the real target first.
- When the goal is achieved, or you're confident it cannot be achieved, \
call finish with success and a concise summary. Do not keep going after \
you have the answer.
- Keep the final summary short and directly answer the goal — it is what \
gets reported back to the user.
"""


async def _emit(job_id: str, event_type: str, message: str) -> dict[str, Any]:
    event = {
        "type": event_type,
        "message": message,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    await manager.send_event(job_id, event)
    return event


def _truncate(text: str, limit: int = 1500) -> str:
    return text if len(text) <= limit else text[:limit] + " …[truncated]"


async def run_agent_loop(job_id: str, page: Page, url: str, goal: str) -> dict[str, Any]:
    logs: list[dict[str, Any]] = []
    screenshot_path: str | None = None

    # Seed with an initial page snapshot so the model isn't flying blind
    # on its very first turn.
    initial_snapshot = await execute_tool(page, job_id, "get_page_content", {})

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Goal: {goal}\n"
                f"Starting URL: {url}\n\n"
                f"Current page:\n{initial_snapshot['result']}"
            ),
        },
    ]

    logs.append(
        await _emit(job_id, "agent.started", f"Agent starting with goal: {goal}")
    )

    for step in range(1, MAX_STEPS + 1):
        try:
            response = await client.chat.completions.create(
                model=GROQ_MODEL,
                messages=messages,
                tools=TOOL_SCHEMAS,
                tool_choice="auto",
                temperature=0.2,
            )
        except Exception as e:  # noqa: BLE001
            logs.append(
                await _emit(job_id, "agent.error", f"LLM call failed: {e}")
            )
            return {
                "status": "FAILED",
                "result": None,
                "logs": logs,
                "screenshot_path": screenshot_path,
            }

        choice = response.choices[0].message

        if choice.content:
            logs.append(
                await _emit(job_id, "agent.thought", _truncate(choice.content))
            )

        # No tool call at all — treat the model's text as its final answer.
        if not choice.tool_calls:
            summary = choice.content or "Agent stopped without calling finish."
            logs.append(await _emit(job_id, "job.completed", summary))
            return {
                "status": "COMPLETED",
                "result": {"summary": summary, "steps_taken": step},
                "logs": logs,
                "screenshot_path": screenshot_path,
            }

        # Record the assistant turn (with its tool calls) before appending results.
        messages.append(
            {
                "role": "assistant",
                "content": choice.content,
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in choice.tool_calls
                ],
            }
        )

        for tool_call in choice.tool_calls:
            tool_name = tool_call.function.name
            try:
                arguments = json.loads(tool_call.function.arguments or "{}")
            except json.JSONDecodeError:
                arguments = {}

            logs.append(
                await _emit(
                    job_id,
                    "agent.tool_call",
                    f"{tool_name}({json.dumps(arguments)})",
                )
            )

            outcome = await execute_tool(page, job_id, tool_name, arguments)

            if outcome.get("screenshot_path"):
                screenshot_path = outcome["screenshot_path"]

            logs.append(
                await _emit(
                    job_id, "agent.tool_result", _truncate(str(outcome["result"]))
                )
            )

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": _truncate(str(outcome["result"]), 4000),
                }
            )

            if outcome.get("finished"):
                success = outcome.get("success", True)
                summary = outcome.get("summary", "")
                status = "COMPLETED" if success else "FAILED"

                logs.append(
                    await _emit(
                        job_id,
                        "job.completed" if success else "job.failed",
                        summary,
                    )
                )

                return {
                    "status": status,
                    "result": {"summary": summary, "steps_taken": step}
                    if success
                    else None,
                    "error": None if success else summary,
                    "logs": logs,
                    "screenshot_path": screenshot_path,
                }

    # Hit MAX_STEPS without the model calling finish.
    logs.append(
        await _emit(
            job_id,
            "job.failed",
            f"Agent stopped after reaching the {MAX_STEPS}-step limit without finishing.",
        )
    )
    return {
        "status": "FAILED",
        "result": None,
        "error": f"Max steps ({MAX_STEPS}) reached without finishing.",
        "logs": logs,
        "screenshot_path": screenshot_path,
    }