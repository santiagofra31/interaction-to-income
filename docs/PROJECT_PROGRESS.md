# PROJECT PROGRESS — Interaction to Income

## وضعیت کلی
- **فاز فعلی:** فاز ۳ (ربات پایه — /start)
- **آخرین به‌روزرسانی:** 2026-12-25
- **وضعیت:** در حال پیشرفت ✅

## محیط توسعه
- **سیستم عامل:** Windows 10
- **Python:** 3.14.11
- **PostgreSQL:** 17.12 (پورت 5432)
- **دیتابیس:** interaction_to_income
- **کاربر دیتابیس:** ii_app
- **مسیر پروژه:** C:\Users\Ali Hosseni\interaction-to-income
- **venv:** فعال (باید قبل از هر کار فعال شود)

## کتابخانه‌های نصب‌شده (نسخه‌های کلیدی)
- python-telegram-bot==21.6
- fastapi==0.115.6
- uvicorn==0.34.0
- sqlalchemy==2.1.10
- psycopg[binary]==3.3.11
- psycopg2-binary==2.9.13
- pydantic==2.14.4
- python-dotenv==1.0.1
- apscheduler==3.10.4

## فایل‌های ایجادشده
- `.env` (تنظیمات واقعی — در GitHub قرار نمی‌گیرد)
- `.env.example`
- `.gitignore`
- `requirements.txt`
- `core/__init__.py`
- `core/config.py`
- `core/database.py` (init_db با ۵ مدل)
- `core/models/__init__.py`
- `core/models/user.py`
- `core/models/group.py`
- `core/models/mandatory_channel.py`
- `core/models/wallet.py`
- `core/models/wallet_transaction.py`
- `docs/PROJECT_PROGRESS.md`

## جداول دیتابیس ساخته‌شده
- `users` ✅
- `groups` ✅
- `mandatory_channels` ✅
- `wallets` ✅
- `wallet_transactions` ✅ (index یکتا روی event_id)

## مراحل تکمیل‌شده
- [x] فاز ۰: تحلیل و معماری
- [x] فاز ۱: آماده‌سازی محیط
- [x] فاز ۲: هسته پروژه و دیتابیس (۵ جدول)

## مراحل باقی‌مانده (MVP)
- [ ] فاز ۳: ربات پایه (/start) — **بعدی**
- [ ] فاز ۴: عضویت اجباری چندکاناله
- [ ] فاز ۵: امتیازدهی پیام
- [ ] فاز ۶: لایک
- [ ] فاز ۷: کیف پول
- [ ] فاز ۸: دستور درآمد
- [ ] فاز ۹: دعوت
- [ ] فاز ۱۰: مدیر گروه
- [ ] فاز ۱۱: گزارش روزانه
- [ ] فاز ۱۲: سکوت ربات
- [ ] فاز ۱۳: پنل مدیریت
- [ ] فاز ۱۴: تست جامع MVP

## خطاهای حل‌شده
1. psycopg2-binary 2.9.10 → 2.9.13 (سازگاری Python 3.14)
2. pydantic 2.11 → 2.14.4
3. SQLAlchemy 2.0.36 → 2.1.10
4. SQLAlchemy 2.1 نیاز به psycopg 3 → نصب `psycopg[binary]`
5. رمز ii_app بازنشانی شد

## نکات مهم
- قبل از هر کار: `.\venv\Scripts\Activate.ps1`
- PATH PostgreSQL: `C:\Program Files\PostgreSQL\17\bin` (موقت)
- رمز `ii_app`: `IiApp_2026_Strong!` (برای جلوگیری از اشتباه، Paste کنید)
- `.env` هرگز در GitHub قرار نگیرد
- `APP_ENV=development` → SQL statements چاپ می‌شوند (طبیعی)

## مرحله بعدی
فاز ۳: ساخت ربات پایه با `/start` — دریافت BOT_TOKEN از @BotFather و ساخت اولین handler.