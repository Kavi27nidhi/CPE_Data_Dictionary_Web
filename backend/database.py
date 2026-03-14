import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

DataBase_url = os.getenv("DataBase_url", "sqlite+aiosqlite:///./cpe_data.db")
engine = create_async_engine(DataBase_url, echo = False)

AsyncSessionLocal = async_sessionmaker(
    bind = engine, class_ = AsyncSession, expire_on_commit = False,
)

class Base(DeclarativeBase):
    pass
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
