import os
import traceback
from datetime import datetime

from playwright.async_api import async_playwright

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


async def run_job(job_id: str, url: str):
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

            title = await page.title()

            logs.append(
                await emit(
                    job_id,
                    "data.extracted",
                    f"Extracted page title: {title}"
                )
            )

            os.makedirs("screenshots", exist_ok=True)

            screenshot_path = f"screenshots/{job_id}.png"

            await page.screenshot(
                path=screenshot_path,
                full_page=True
            )

            logs.append(
                await emit(
                    job_id,
                    "screenshot.captured",
                    "Screenshot captured successfully"
                )
            )

            result = {
                "title": title,
                "url": url
            }

            logs.append(
                await emit(
                    job_id,
                    "job.completed",
                    "Automation completed successfully"
                )
            )

            return {
                "status": "COMPLETED",
                "result": result,
                "logs": logs,
                "screenshot_path": screenshot_path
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