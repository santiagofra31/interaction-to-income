"""
Bot runner with self-restart for GitHub Actions.
Runs the bot for MAX_RUNTIME_SECONDS, then triggers the next workflow run.
"""
import asyncio
import logging
import os
import signal
import sys

logger = logging.getLogger(__name__)

MAX_RUNTIME = int(os.getenv("MAX_RUNTIME_SECONDS", "19200"))  # 5h20m


async def run_with_timeout(app, scheduler=None):
    """Run the bot, then cleanly stop and trigger next run."""
    stop_event = asyncio.Event()

    def handle_signal(signum, frame):
        logger.info(f"Received signal {signum}, stopping...")
        stop_event.set()

    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)

    # Start scheduler inside event loop (Python 3.14 compatible)
    if scheduler is not None:
        scheduler.start()
        logger.info("Scheduler started inside event loop")

    # Start polling in background
    polling_task = asyncio.create_task(app.run_polling())

    try:
        await asyncio.wait_for(stop_event.wait(), timeout=MAX_RUNTIME)
    except asyncio.TimeoutError:
        logger.info(f"Max runtime {MAX_RUNTIME}s reached, stopping bot...")
        await app.stop()
        polling_task.cancel()
        try:
            await polling_task
        except asyncio.CancelledError:
            pass

        # Trigger next run
        await trigger_next_run()
        sys.exit(0)


async def trigger_next_run():
    """Trigger the next workflow run via GitHub API."""
    import httpx

    token = os.getenv("PERSONAL_TOKEN")
    repo = os.getenv("GITHUB_REPOSITORY")
    if not token or not repo:
        logger.warning("PERSONAL_TOKEN or GITHUB_REPOSITORY not set, cannot trigger next run")
        return

    url = f"https://api.github.com/repos/{repo}/actions/workflows/tg-bot.yml/dispatches"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github.v3+json",
    }
    payload = {"ref": "main"}

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, headers=headers, json=payload, timeout=30)
            if resp.status_code == 204:
                logger.info("Successfully triggered next workflow run")
            else:
                logger.error(f"Failed to trigger next run: {resp.status_code} {resp.text}")
    except Exception as e:
        logger.error(f"Error triggering next run: {e}")