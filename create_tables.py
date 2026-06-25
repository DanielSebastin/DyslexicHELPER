"""Create (or recreate) all database tables directly.

Usage:
    python create_tables.py          # create tables if missing
    python create_tables.py --reset  # DROP all tables, then recreate (DEV ONLY)
"""

import asyncio
import sys

from app.db.engine import engine
from app.db.models import Base


async def create_all(reset: bool = False):
    async with engine.begin() as conn:
        if reset:
            print("Dropping all tables...")
            await conn.run_sync(Base.metadata.drop_all)
        print("Creating all tables...")
        await conn.run_sync(Base.metadata.create_all)
    print("Done.")
    await engine.dispose()


if __name__ == "__main__":
    reset = "--reset" in sys.argv
    asyncio.run(create_all(reset=reset))
