import os
import traceback
from datetime import datetime

from playwright.async_api import async_playwright

from .agent import run_agent_loop
from .websocket_manager import manager


async def emit(job_id: str, event_type: str, message: str):
    event = {
        "type": event_type,
        "message": message,
        "timestamp": datetime.utcnow().isoformat()
    }

    print("Sending event:", event)

    await manager.send_event(job_id, event)

    return event


async def run_job(job_id: str, url: str, goal: str):
    browser = None

    logs = []

    try:
        async with async_playwright() as p:

            logs.append(
                await emit(
                    job_id,
                    "browser.launching",
                    "Launching Chromium browser"
                )
            )

            browser = await p.chromium.launch(
                headless=True
            )

            logs.append(
                await emit(
                    job_id,
                    "browser.launched",
                    "Chromium launched successfully"
                )
            )

            page = await browser.new_page()

            logs.append(
                await emit(
                    job_id,
                    "page.navigating",
                    f"Navigating to {url}"
                )
            )

            await page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            logs.append(
                await emit(
                    job_id,
                    "page.loaded",
                    f"Page loaded: {url}"
                )
            )

            # Hand off to the LLM-driven agent loop — it takes it from here:
            # deciding what to click/type/extract based on `goal`, emitting
            # its own agent.* events, and returning the same
            # {status, result, logs, screenshot_path} shape this function
            # already returns.
            agent_outcome = await run_agent_loop(job_id, page, url, goal)

            logs.extend(agent_outcome.get("logs", []))

            if agent_outcome["status"] == "COMPLETED":
                return {
                    "status": "COMPLETED",
                    "result": agent_outcome.get("result"),
                    "logs": logs,
                    "screenshot_path": agent_outcome.get("screenshot_path"),
                }
            else:
                return {
                    "status": "FAILED",
                    "error": agent_outcome.get("error", "Agent did not complete the goal."),
                    "logs": logs,
                    "screenshot_path": agent_outcome.get("screenshot_path"),
                }

    except Exception as e:

        clean_error = str(e)

        print(clean_error)

        logs.append(
            await emit(
                job_id,
                "job.failed",
                clean_error
            )
        )

        return {
            "status": "FAILED",
            "error": clean_error,
            "logs": logs
        }

    finally:
        if browser:
            try:
                await browser.close()

                print("Browser closed successfully")

            except Exception as cleanup_error:
                print("Browser cleanup failed:")
                print(cleanup_error)