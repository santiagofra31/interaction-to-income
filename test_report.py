import asyncio
from datetime import date
from telegram import Bot
from telegram.request import HTTPXRequest
from core.config import settings
from services.daily_report import get_group_daily_stats, generate_report_text
from core.database import SessionLocal
from core.models.group import Group

# Cloudflare Worker proxy URL
PROXY_URL = "https://tg-api-proxy.santiagofra31.workers.dev"


async def test():
    # Bot با پروکسی
    request = HTTPXRequest(
        connection_pool_size=8,
        connect_timeout=30.0,
        read_timeout=30.0,
    )
    bot = Bot(
        token=settings.BOT_TOKEN,
        base_url=f"{PROXY_URL}/bot",
        base_file_url=f"{PROXY_URL}/file/bot",
        request=request,
    )

    db = SessionLocal()
    groups = db.query(Group).filter(Group.is_active == True).all()
    db.close()

    test_date = date(2026, 12, 30)

    for g in groups:
        stats = get_group_daily_stats(g.telegram_group_id, test_date)
        print(
            f"Group {g.title}: active={stats['active_users']} "
            f"msgs={stats['valid_messages']} reactions={stats['reactions']} "
            f"reward={stats['total_reward']}"
        )

        if stats["active_users"] == 0 and stats["valid_messages"] == 0:
            print("No activity, skipping")
            continue

        text = generate_report_text(g.title or "گروه", stats)
        await bot.send_message(
            chat_id=g.telegram_group_id,
            text=text,
            parse_mode="HTML",
        )
        print("Report sent to group", g.telegram_group_id)


asyncio.run(test())