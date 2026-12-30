"""
Bot runner with self-restart for GitHub Actions.
Simple version: runs bot with manual async API, then triggers next workflow run.
"""
import asyncio
import logging
import os
import sys

from telegram import Update

logger = logging.getLogger(__name__)

MAX_RUNTIME = int(os.getenv("MAX_RUNTIME_SECONDS", "19200"))  # 5h20m


async def run_with_timeout(app, scheduler=None):
    """Run the bot, then trigger next run after timeout."""
    # Manual async setup
    await app.initialize()
    await app.start()
    await app.updater.start_polling(allowed_updates=Update.ALL_TYPES)
    logger.info("Bot polling started (manual async mode)")

    # Start scheduler if provided
    if scheduler is not None:
        scheduler.start()
        logger.info("Scheduler started inside event loop")

    # Wait for timeout
    try:
        await asyncio.sleep(MAX_RUNTIME)
    except asyncio.CancelledError:
        pass

    logger.info(f"Max runtime {MAX_RUNTIME}s reached, stopping bot...")

    # Clean shutdown
    try:
        await app.updater.stop()
        await app.stop()
        await app.shutdown()
    except Exception as e:
        logger.warning(f"Error during shutdown: {e}")

    # Trigger next run
    await trigger_next_run()
    sys.exit(0)


async def trigger_next_run():
    """Trigger the next workflow run via GitHub API."""
    import httpx

    token = os.getenv("PERSONAL_TOKEN")
    repo = os.getenv("GITHUB_REPOSITORY")
    if not token or not repo:
        logger.warning("PERSONAL_TOKEN or GITHUB_REPOSITORY not set")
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