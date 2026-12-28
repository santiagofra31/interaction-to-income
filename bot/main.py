"""
Main entry point for the Telegram bot.
MVP Phase 3+4+5+6+7+8+9: /start, mandatory channels, scoring, reactions,
income, referrals, daily reports, group auto-registration.
Supports both local execution and GitHub Actions with self-restart.
"""
import asyncio
import logging
import os
from datetime import date, timedelta, timezone

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    MessageReactionHandler,
    ChatMemberHandler,
    ContextTypes,
    filters,
)
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from core.config import settings
from core.database import SessionLocal
from core.models.user import User
from core.models.group import Group
from core.models.daily_report import DailyReport
from services.mandatory_channel import get_missing_channels
from services.scoring import award_message_reward
from services.reaction import POSITIVE_REACTIONS, process_reaction
from services.wallet import get_wallet_summary
from services.referral import (
    register_referral,
    pay_referral_reward,
    get_referral_stats,
)
from services.daily_report import (
    get_group_daily_stats,
    generate_report_text,
    save_and_get_report,
)

# Logging setup
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# Cloudflare Worker proxy URL
PROXY_URL = "https://tg-api-proxy.santiagofra31.workers.dev"

# Callback data
CB_CHECK_MEMBERSHIP = "check_membership"
CB_INCOME = "show_income"
CB_INVITE = "show_invite"

# Referral reward (Toman)
INVITE_REWARD = 10000

# Tehran timezone
TEHRAN_TZ = timezone(timedelta(hours=3, minutes=30))


def build_channels_keyboard(channels) -> InlineKeyboardMarkup:
    """Build inline keyboard with join buttons for each channel + check button."""
    buttons = []
    for ch in channels:
        if ch.invite_link:
            buttons.append([InlineKeyboardButton(
                f"عضویت در {ch.title or ch.username or 'کانال'}",
                url=ch.invite_link,
            )])
    buttons.append([InlineKeyboardButton(
        "✅ بررسی عضویت من",
        callback_data=CB_CHECK_MEMBERSHIP,
    )])
    return InlineKeyboardMarkup(buttons)


def build_main_menu() -> InlineKeyboardMarkup:
    """Build main menu keyboard for private chat."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💰 درآمد من", callback_data=CB_INCOME)],
        [InlineKeyboardButton("🔗 لینک دعوت من", callback_data=CB_INVITE)],
    ])


def format_income_report(summary: dict) -> str:
    """Format wallet summary as a readable Persian message."""
    return (
        "💰 <b>گزارش درآمد شما</b>\n\n"
        f"موجودی قابل استفاده: <b>{summary['available']:,}</b> تومان\n"
        f"در انتظار تأیید: <b>{summary['pending']:,}</b> تومان\n\n"
        f"📅 امروز: <b>{summary['today']:,}</b> تومان\n"
        f"📅 دیروز: <b>{summary['yesterday']:,}</b> تومان\n"
        f"📆 هفته: <b>{summary['week']:,}</b> تومان\n"
        f"🗓 ماه: <b>{summary['month']:,}</b> تومان\n\n"
        f"📈 مجموع دریافتی: <b>{summary['total_earned']:,}</b> تومان\n"
        f"📉 مجموع مصرف‌شده: <b>{summary['total_spent']:,}</b> تومان"
    )


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start command with mandatory channel check and referral processing."""
    user = update.effective_user
    if user is None:
        return

    telegram_id = user.id
    username = user.username
    first_name = user.first_name
    last_name = user.last_name
    language_code = user.language_code

    is_new_user = False

    db = SessionLocal()
    try:
        db_user = db.query(User).filter(User.telegram_id == telegram_id).first()
        if db_user is None:
            db_user = User(
                telegram_id=telegram_id,
                username=username,
                first_name=first_name,
                last_name=last_name,
                language_code=language_code,
            )
            db.add(db_user)
            db.commit()
            db.refresh(db_user)
            is_new_user = True
            logger.info(f"New user registered: {telegram_id} ({username})")
        else:
            changed = False
            if db_user.username != username:
                db_user.username = username
                changed = True
            if db_user.first_name != first_name:
                db_user.first_name = first_name
                changed = True
            if db_user.last_name != last_name:
                db_user.last_name = last_name
                changed = True
            if changed:
                db.commit()
    finally:
        db.close()

    # Process referral parameter (e.g. /start REF123 or /start 123456789)
    if is_new_user and context.args:
        ref_arg = context.args[0]
        ref_id_str = ref_arg.replace("REF", "") if ref_arg.startswith("REF") else ref_arg
        try:
            referrer_telegram_id = int(ref_id_str)
            if referrer_telegram_id != telegram_id:
                register_referral(referrer_telegram_id, telegram_id)
        except ValueError:
            pass

    bot = context.bot
    missing = await get_missing_channels(bot, telegram_id)

    if missing:
        text = (
            f"سلام {first_name or 'دوست عزیز'}! 👋\n\n"
            f"برای استفاده از ربات، لطفاً ابتدا در کانال‌های زیر عضو شوید:\n"
        )
        await update.message.reply_text(
            text,
            reply_markup=build_channels_keyboard(missing),
        )
        return

    # User is member of all channels → pay referral reward if applicable
    reward = pay_referral_reward(telegram_id)
    if reward > 0:
        db = SessionLocal()
        try:
            referred = db.query(User).filter(User.telegram_id == telegram_id).first()
            if referred and referred.referrer_id:
                referrer = db.query(User).filter(
                    User.telegram_id == referred.referrer_id
                ).first()
                if referrer:
                    try:
                        await context.bot.send_message(
                            chat_id=referrer.telegram_id,
                            text=(
                                "🎉 یک دعوت موفق انجام شد!\n"
                                f"{reward:,} تومان به کیف پول شما واریز شد."
                            ),
                        )
                    except Exception as e:
                        logger.warning(
                            f"Could not notify referrer {referrer.telegram_id}: {e}"
                        )
        finally:
            db.close()

    welcome = (
        f"سلام {first_name or 'دوست عزیز'}! 👋\n\n"
        f"به ربات «تعامل تا درآمد» خوش آمدید.\n"
        f"از منوی زیر می‌توانید از امکانات ربات استفاده کنید."
    )
    await update.message.reply_text(welcome, reply_markup=build_main_menu())


async def check_membership_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handle 'بررسی عضویت من' button click."""
    query = update.callback_query
    await query.answer()

    user = update.effective_user
    if user is None:
        return

    bot = context.bot
    missing = await get_missing_channels(bot, user.id)

    if missing:
        await query.edit_message_text(
            "هنوز عضو همه کانال‌ها نشده‌اید. لطفاً دوباره تلاش کنید:",
            reply_markup=build_channels_keyboard(missing),
        )
        return

    # Membership confirmed → pay referral reward if applicable
    reward = pay_referral_reward(user.id)
    if reward > 0:
        db = SessionLocal()
        try:
            referred = db.query(User).filter(User.telegram_id == user.id).first()
            if referred and referred.referrer_id:
                referrer = db.query(User).filter(
                    User.telegram_id == referred.referrer_id
                ).first()
                if referrer:
                    try:
                        await context.bot.send_message(
                            chat_id=referrer.telegram_id,
                            text=(
                                "🎉 یک دعوت موفق انجام شد!\n"
                                f"{reward:,} تومان به کیف پول شما واریز شد."
                            ),
                        )
                    except Exception as e:
                        logger.warning(
                            f"Could not notify referrer {referrer.telegram_id}: {e}"
                        )
        finally:
            db.close()

    await query.edit_message_text(
        f"سلام {user.first_name or 'دوست عزیز'}! 👋\n\n"
        f"عضویت شما تأیید شد. به ربات خوش آمدید!",
        reply_markup=build_main_menu(),
    )


async def income_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handle 'درآمد من' button click (private chat only)."""
    query = update.callback_query
    await query.answer()

    user = update.effective_user
    if user is None:
        return

    chat = update.effective_chat
    if chat is None or chat.type != "private":
        await query.answer("این امکان فقط در چت خصوصی ربات در دسترس است.", show_alert=True)
        return

    summary = get_wallet_summary(user.id)
    if summary is None:
        await query.edit_message_text("حساب کاربری شما یافت نشد. لطفاً /start بفرستید.")
        return

    text = format_income_report(summary)
    await query.edit_message_text(
        text,
        parse_mode="HTML",
        reply_markup=build_main_menu(),
    )


async def invite_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handle 'لینک دعوت من' button click."""
    query = update.callback_query
    await query.answer()

    user = update.effective_user
    if user is None:
        return

    stats = get_referral_stats(user.id)
    invite_link = f"https://t.me/{settings.BOT_USERNAME}?start=REF{user.id}"

    text = (
        "🔗 <b>لینک دعوت شما</b>\n\n"
        f"<code>{invite_link}</code>\n\n"
        f"👥 تعداد دعوت‌های شما: <b>{stats['count']}</b>\n"
        f"✅ دعوت‌های موفق (پاداش گرفته): <b>{stats['paid_count']}</b>\n"
        f"💰 درآمد حاصل از دعوت: <b>{stats['total_earned']:,}</b> تومان\n\n"
        "با اشتراک‌گذاری این لینک، به ازای هر کاربر جدیدی که عضو کانال‌ها شود، "
        f"<b>{INVITE_REWARD:,}</b> تومان دریافت می‌کنید."
    )
    await query.edit_message_text(
        text,
        parse_mode="HTML",
        reply_markup=build_main_menu(),
    )


async def income_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handle /income command (private chat only)."""
    user = update.effective_user
    if user is None:
        return

    chat = update.effective_chat
    if chat is None or chat.type != "private":
        return

    summary = get_wallet_summary(user.id)
    if summary is None:
        await update.message.reply_text("حساب کاربری شما یافت نشد. لطفاً /start بفرستید.")
        return

    text = format_income_report(summary)
    await update.message.reply_text(
        text,
        parse_mode="HTML",
        reply_markup=build_main_menu(),
    )


async def group_message_handler(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """
    Handle messages in groups.
    Silent by default: only awards reward, no reply.
    """
    message = update.message
    if message is None or message.text is None:
        return

    user = update.effective_user
    if user is None or user.is_bot:
        return

    chat = update.effective_chat
    if chat is None or chat.type not in ("group", "supergroup"):
        return

    if message.text.startswith("/"):
        return

    if message.text.strip() == "درآمد":
        return

    reward = award_message_reward(
        telegram_id=user.id,
        chat_id=chat.id,
        message_id=message.message_id,
        text=message.text,
    )
    if reward > 0:
        logger.info(
            f"Message reward: user={user.id} chat={chat.id} msg={message.message_id} +{reward}"
        )


async def reaction_handler(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handle message reaction updates (silent)."""
    reaction_update = update.message_reaction
    if reaction_update is None:
        return

    user = reaction_update.user
    if user is None:
        return

    chat = reaction_update.chat
    if chat is None or chat.type not in ("group", "supergroup"):
        return

    for rt in reaction_update.new_reaction:
        emoji = getattr(rt, "emoji", None)
        if emoji and emoji in POSITIVE_REACTIONS:
            reward = process_reaction(
                chat_id=chat.id,
                message_id=reaction_update.message_id,
                reactor_telegram_id=user.id,
                reaction_type=emoji,
            )
            if reward > 0:
                logger.info(
                    f"Reaction reward: reactor={user.id} chat={chat.id} "
                    f"msg={reaction_update.message_id} type={emoji} +{reward}"
                )
            break


async def handle_my_chat_member(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Register group automatically when bot is added as admin or member."""
    chat_member = update.my_chat_member
    if chat_member is None:
        return

    chat = chat_member.chat
    if chat.type not in ("group", "supergroup"):
        return

    new_status = chat_member.new_chat_member.status
    if new_status not in ("administrator", "member"):
        return

    db = SessionLocal()
    try:
        group = db.query(Group).filter(
            Group.telegram_group_id == chat.id
        ).first()
        if group is None:
            group = Group(
                telegram_group_id=chat.id,
                title=chat.title,
                username=chat.username,
                settings={"report_to_group": True, "report_enabled": True},
                is_active=True,
            )
            db.add(group)
            db.commit()
            logger.info(f"Group registered: {chat.id} ({chat.title})")
    finally:
        db.close()


async def send_daily_reports(bot):
    """Send daily reports to all registered groups."""
    db = SessionLocal()
    try:
        groups = db.query(Group).filter(Group.is_active == True).all()  # noqa: E712
    finally:
        db.close()

    today = date.today()
    for group in groups:
        try:
            stats = get_group_daily_stats(group.telegram_group_id, today)
            if stats["active_users"] == 0 and stats["valid_messages"] == 0:
                continue  # No activity, skip

            # Check if report already sent
            db = SessionLocal()
            try:
                existing = (
                    db.query(DailyReport)
                    .filter(
                        DailyReport.group_id == group.telegram_group_id,
                        DailyReport.report_date == today,
                    )
                    .first()
                )
                if existing and existing.sent_to_group:
                    continue
            finally:
                db.close()

            text = generate_report_text(group.title or "گروه", stats)

            # Send to group (default behavior)
            await bot.send_message(
                chat_id=group.telegram_group_id,
                text=text,
                parse_mode="HTML",
            )

            # Save report to DB
            save_and_get_report(group.telegram_group_id, today, text)
            db = SessionLocal()
            try:
                report = (
                    db.query(DailyReport)
                    .filter(
                        DailyReport.group_id == group.telegram_group_id,
                        DailyReport.report_date == today,
                    )
                    .first()
                )
                if report:
                    report.sent_to_group = True
                    db.commit()
            finally:
                db.close()

            logger.info(f"Daily report sent to group {group.telegram_group_id}")
        except Exception as e:
            logger.error(
                f"Error sending daily report to group {group.telegram_group_id}: {e}"
            )


def main() -> None:
    """Start the bot."""
    if not settings.BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is not set in .env")

    logger.info(f"Starting bot @{settings.BOT_USERNAME} via proxy {PROXY_URL}...")

    app = (
        Application.builder()
        .token(settings.BOT_TOKEN)
        .base_url(f"{PROXY_URL}/bot")
        .base_file_url(f"{PROXY_URL}/file/bot")
        .build()
    )

    # Handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("income", income_command))
    app.add_handler(CallbackQueryHandler(
        check_membership_callback, pattern=f"^{CB_CHECK_MEMBERSHIP}$"
    ))
    app.add_handler(CallbackQueryHandler(
        income_callback, pattern=f"^{CB_INCOME}$"
    ))
    app.add_handler(CallbackQueryHandler(
        invite_callback, pattern=f"^{CB_INVITE}$"
    ))
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND & filters.ChatType.GROUPS,
        group_message_handler,
    ))
    app.add_handler(MessageReactionHandler(
        reaction_handler,
        message_reaction_types=MessageReactionHandler.MESSAGE_REACTION_UPDATED,
    ))
    app.add_handler(ChatMemberHandler(
        handle_my_chat_member,
        ChatMemberHandler.MY_CHAT_MEMBER,
    ))

    # Start scheduler for daily reports (23:59 Tehran time)
    scheduler = AsyncIOScheduler(timezone="Asia/Tehran")
    scheduler.add_job(
        send_daily_reports,
        "cron",
        hour=23,
        minute=59,
        args=[app.bot],
    )
    scheduler.start()
    logger.info("Daily report scheduler started (23:59 Asia/Tehran)")

    # Run with timeout for GitHub Actions, or normally locally
    if os.getenv("GITHUB_ACTIONS") == "true":
        from bot.runner import run_with_timeout
        logger.info("Running under GitHub Actions with self-restart")
        asyncio.run(run_with_timeout(app))
    else:
        logger.info("Bot is running. Press Ctrl+C to stop.")
        app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()