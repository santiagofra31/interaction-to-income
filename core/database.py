"""
Database connection and session management.
Uses SQLAlchemy 2.1.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from core.config import settings


class Base(DeclarativeBase):
    """Base class for all ORM models."""
    pass


# Create engine (connection pool)
engine = create_engine(
    settings.DATABASE_URL,
    echo=(settings.APP_ENV == "development"),  # Print SQL in dev mode
    pool_pre_ping=True,  # Verify connection before use
    future=True,
)

# Session factory
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


def get_db():
    """
    Dependency for FastAPI endpoints.
    Yields a database session and closes it after use.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all tables. Import models before calling this."""
    # Import all models here so they are registered with Base.metadata
    from core.models import user  # noqa: F401
    from core.models import group  # noqa: F401
    from core.models import mandatory_channel  # noqa: F401
    from core.models import wallet  # noqa: F401
    from core.models import wallet_transaction  # noqa: F401
    from core.models import user_channel_membership  # noqa: F401
    from core.models import activity  # noqa: F401
    from core.models import reaction  # noqa: F401
    from core.models import referral  # noqa: F401
    from core.models import daily_report  # noqa: F401
    Base.metadata.create_all(bind=engine)