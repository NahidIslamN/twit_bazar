from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.pool import NullPool

DATABASE_URL = "sqlite+aiosqlite:///./main_db.sqlite3"

# Async SQLite engine with proper configuration
engine = create_async_engine(
    DATABASE_URL,
    echo=True,                 # change to False in production
    future=True,
    poolclass=NullPool,        # Disable connection pooling for SQLite
    connect_args={
        "timeout": 30,         # Increase timeout to 30 seconds
        "check_same_thread": False
    }
)

# Async Session
AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

# Model Base
Base = declarative_base()

# FastAPI DB dependency
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
