"""
app/tools.py

Wraps Playwright page actions as LLM-callable "tools" for the agent loop.

Each tool function:
  - takes the live Playwright `page` plus its declared arguments
  - returns a short string result that gets fed back to the LLM as the
    tool call's result (keep these concise — they go straight into the
    conversation history / token budget)

TOOL_SCHEMAS is in OpenAI-style function-calling format, which Groq's
chat completions API also uses. Pass TOOL_SCHEMAS as the `tools` param
in your Groq request, and dispatch incoming tool_calls through
execute_tool() below.
"""

from __future__ import annotations

from typing import Any

from playwright.async_api import Page, TimeoutError as PlaywrightTimeoutError


# ---------------------------------------------------------------------------
# Tool schemas (what the LLM sees)
# ---------------------------------------------------------------------------

TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "goto",
            "description": (
                "Navigate the browser to a URL. Use this to move to a new "
                "page, including following a link you've already noted the "
                "href for."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "Fully-qualified URL to navigate to.",
                    }
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_page_content",
            "description": (
                "Get a condensed, text-focused snapshot of the current page: "
                "visible text plus a list of interactive elements (links, "
                "buttons, inputs) with short CSS selectors you can use with "
                "click/type_text/extract_text/wait_for_selector. Call this "
                "after every navigation before deciding your next action — "
                "you cannot see the page any other way."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "click",
            "description": "Click an element on the current page.",
            "parameters": {
                "type": "object",
                "properties": {
                    "selector": {
                        "type": "string",
                        "description": "CSS selector of the element to click.",
                    }
                },
                "required": ["selector"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "type_text",
            "description": (
                "Type text into an input, textarea, or contenteditable "
                "element. Clears the field first."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "selector": {
                        "type": "string",
                        "description": "CSS selector of the field to type into.",
                    },
                    "text": {
                        "type": "string",
                        "description": "Text to type into the field.",
                    },
                    "press_enter": {
                        "type": "boolean",
                        "description": "Press Enter after typing (e.g. to submit a search box). Default false.",
                    },
                },
                "required": ["selector", "text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "extract_text",
            "description": (
                "Extract the visible text of a specific element or set of "
                "matching elements. Use this to pull a precise value (a "
                "price, a title, a list of results) once you know the "
                "selector, rather than re-reading the whole page."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "selector": {
                        "type": "string",
                        "description": "CSS selector to extract text from. If it matches multiple elements, text from all of them is returned.",
                    }
                },
                "required": ["selector"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "wait_for_selector",
            "description": (
                "Wait for an element to appear on the page before continuing. "
                "Use this after an action that triggers a dynamic page "
                "update (e.g. after clicking 'Search') if you expect new "
                "content to load."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "selector": {
                        "type": "string",
                        "description": "CSS selector to wait for.",
                    },
                    "timeout_ms": {
                        "type": "integer",
                        "description": "Max time to wait in milliseconds. Default 8000.",
                    },
                },
                "required": ["selector"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "screenshot",
            "description": (
                "Capture a full-page screenshot of the current page state. "
                "Use sparingly — usually once near the end of the run."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "finish",
            "description": (
                "Call this when the goal has been achieved (or you've "
                "determined it cannot be achieved). Ends the run."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "success": {
                        "type": "boolean",
                        "description": "Whether the goal was achieved.",
                    },
                    "summary": {
                        "type": "string",
                        "description": "Concise final answer/summary to report back to the user.",
                    },
                },
                "required": ["success", "summary"],
            },
        },
    },
]


# ---------------------------------------------------------------------------
# Tool implementations (what actually runs)
# ---------------------------------------------------------------------------

MAX_CONTENT_CHARS = 1500  # page TEXT budget — kept tight so it never crowds out selectors
MAX_INTERACTIVE_ELEMENTS = 40


async def _goto(page: Page, url: str) -> str:
    await page.goto(url, wait_until="domcontentloaded", timeout=30000)
    title = await page.title()
    return f"Navigated to {url}. Page title: {title!r}"


async def _get_page_content(page: Page) -> str:
    # Visible text, trimmed.
    body_text = await page.evaluate(
        "() => document.body ? document.body.innerText : ''"
    )
    body_text = " ".join(body_text.split())[:MAX_CONTENT_CHARS]

    # Interactive elements with short selectors the LLM can reuse.
    #
    # IMPORTANT: we tag each element with a unique data-agent-ref attribute
    # rather than computing a CSS nth-of-type/nth-child style selector.
    # nth-of-type counts same-tag SIBLINGS under the same parent — it does
    # NOT correspond to an element's position in querySelectorAll results
    # unless the DOM happens to be flat. On any real, deeply nested page
    # (React apps especially) that assumption breaks immediately and every
    # generated selector matches the wrong element or nothing at all.
    # Stamping a unique attribute guarantees the returned selector matches
    # exactly the element we mean, regardless of DOM shape.
    elements = await page.evaluate(
        """
        () => {
            const els = Array.from(document.querySelectorAll(
                'a, button, input, textarea, select, [role="button"]'
            )).slice(0, %d);

            return els.map((el, i) => {
                el.setAttribute('data-agent-ref', String(i));

                const tag = el.tagName.toLowerCase();
                const text = (
                    el.innerText ||
                    el.value ||
                    el.placeholder ||
                    el.getAttribute('aria-label') ||
                    ''
                ).trim().slice(0, 60);

                const selector = `[data-agent-ref="${i}"]`;

                return `${tag} "${text}" -> ${selector}`;
            }).join('\\n');
        }
        """
        % MAX_INTERACTIVE_ELEMENTS
    )

    # Elements (selectors the model needs to act) go FIRST. Page text is
    # useful context but is the part safe to lose to downstream truncation
    # — the model can always call get_page_content again for more text, but
    # it can't act at all without seeing a selector.
    return (
        f"INTERACTIVE ELEMENTS (selector to use is after '->'):\n{elements}\n\n"
        f"PAGE TEXT:\n{body_text}"
    )


async def _click(page: Page, selector: str) -> str:
    await page.click(selector, timeout=8000)
    return f"Clicked {selector!r}"


async def _type_text(
    page: Page, selector: str, text: str, press_enter: bool = False
) -> str:
    await page.fill(selector, text, timeout=8000)
    if press_enter:
        await page.press(selector, "Enter")
    return f"Typed into {selector!r}" + (" and pressed Enter" if press_enter else "")


async def _extract_text(page: Page, selector: str) -> str:
    locator = page.locator(selector)
    count = await locator.count()
    if count == 0:
        return f"No elements matched {selector!r}"
    texts = [
        (await locator.nth(i).inner_text()).strip()
        for i in range(min(count, 20))
    ]
    return "\n".join(t for t in texts if t) or f"Elements matched but had no text ({selector!r})"


async def _wait_for_selector(page: Page, selector: str, timeout_ms: int = 8000) -> str:
    try:
        await page.wait_for_selector(selector, timeout=timeout_ms)
        return f"{selector!r} appeared"
    except PlaywrightTimeoutError:
        return f"Timed out waiting for {selector!r} after {timeout_ms}ms"


async def _screenshot(page: Page, job_id: str) -> tuple[str, str]:
    import os

    os.makedirs("screenshots", exist_ok=True)
    path = f"screenshots/{job_id}.png"
    await page.screenshot(path=path, full_page=True)
    return "Screenshot captured", path


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------

class ToolError(Exception):
    """Raised when a tool call fails; message is safe to show the LLM."""


async def execute_tool(
    page: Page, job_id: str, tool_name: str, arguments: dict[str, Any]
) -> dict[str, Any]:
    """
    Runs a single tool call and returns a dict:
      {"result": str, "screenshot_path": str | None, "finished": bool, "success": bool | None, "summary": str | None}

    Catches Playwright errors and turns them into a result string instead of
    raising, so the agent loop can feed the failure back to the LLM (which
    may retry with a different selector) rather than crashing the job.
    """
    try:
        if tool_name == "goto":
            result = await _goto(page, arguments["url"])
        elif tool_name == "get_page_content":
            result = await _get_page_content(page)
        elif tool_name == "click":
            result = await _click(page, arguments["selector"])
        elif tool_name == "type_text":
            result = await _type_text(
                page,
                arguments["selector"],
                arguments["text"],
                arguments.get("press_enter", False),
            )
        elif tool_name == "extract_text":
            result = await _extract_text(page, arguments["selector"])
        elif tool_name == "wait_for_selector":
            result = await _wait_for_selector(
                page, arguments["selector"], arguments.get("timeout_ms", 8000)
            )
        elif tool_name == "screenshot":
            result, path = await _screenshot(page, job_id)
            return {"result": result, "screenshot_path": path, "finished": False}
        elif tool_name == "finish":
            return {
                "result": arguments.get("summary", ""),
                "screenshot_path": None,
                "finished": True,
                "success": arguments.get("success", True),
                "summary": arguments.get("summary", ""),
            }
        else:
            result = f"Unknown tool: {tool_name}"

        return {"result": result, "screenshot_path": None, "finished": False}

    except PlaywrightTimeoutError as e:
        return {
            "result": f"Timeout error running {tool_name}: {e}",
            "screenshot_path": None,
            "finished": False,
        }
    except Exception as e:  # noqa: BLE001 — deliberately broad: feed any failure back to the LLM
        return {
            "result": f"Error running {tool_name}: {e}",
            "screenshot_path": None,
            "finished": False,
        }