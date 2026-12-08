"""GET /health against real PostgreSQL and Redis."""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.integration


async def test_health_reports_ok_against_the_real_stack(
    raw_client: AsyncClient,
) -> None:
    response = await raw_client.get("/health")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["database"] == "ok"
    assert body["redis"] == "ok"
