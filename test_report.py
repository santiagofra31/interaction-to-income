import asyncio
from datetime import date
from telegram import Bot
from core.config import settings
from services.daily_report import get_group_daily_stats, generate_report_text
from core.database import SessionLocal
from core.models.group import Group


async def test():
    bot = Bot(token=settings.BOT_TOKEN)
    db = SessionLocal()
    groups = db.query(Group).filter(Group.is_active == True).all()
    db.close()

    for g in groups:
        stats = get_group_daily_stats(g.telegram_group_id, date.today())
        print(f"Group {g.title}: active={stats['active_users']} msgs={stats['valid_messages']} reactions={stats['reactions']} reward={stats['total_reward']}")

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