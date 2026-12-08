"""app.db.session against real PostgreSQL."""

import pytest
from sqlalchemy import text

from app.db.session import SessionLocal

pytestmark = pytest.mark.integration


async def test_postgres_answers_select_1() -> None:
    async with SessionLocal() as session:
        assert (await session.execute(text("SELECT 1"))).scalar_one() == 1
