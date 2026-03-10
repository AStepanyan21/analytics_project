from decimal import Decimal
from io import StringIO
from unittest.mock import AsyncMock, Mock, patch

import httpx
import pytest
from django.core.management.base import CommandError

from products.management.commands.parse_wb_async import (
    BASE_URL,
    HEADERS,
    MAX_RETRIES,
    Command,
)
from products.models import Product


@pytest.fixture
def command():
    cmd = Command()
    cmd.stdout = StringIO()
    return cmd


@pytest.mark.asyncio
async def test_fetch_page_returns_json_on_success(command):
    client = AsyncMock()
    response = Mock()
    response.json.return_value = {"data": {"products": []}}
    response.raise_for_status.return_value = None
    client.get.return_value = response

    data = await command.fetch_page(client, "laptop", 2)

    assert data == {"data": {"products": []}}
    client.get.assert_awaited_once_with(
        BASE_URL.format(query="laptop", page=2),
        headers=HEADERS,
        timeout=10,
    )


@pytest.mark.asyncio
async def test_fetch_page_returns_none_on_error(command):
    client = AsyncMock()
    client.get.side_effect = httpx.HTTPError("boom")

    with pytest.raises(CommandError, match="Failed to fetch page 1: boom"):
        await command.fetch_page(client, "laptop", 1)


@pytest.mark.asyncio
async def test_fetch_page_retries_429_and_succeeds(command):
    rate_limited_response = Mock()
    rate_limited_response.status_code = 429
    success_response = Mock()
    success_response.raise_for_status.return_value = None
    success_response.json.return_value = {"data": {"products": []}}

    client = AsyncMock()
    client.get.side_effect = [
        httpx.HTTPStatusError(
            "429 Too Many Requests",
            request=Mock(),
            response=rate_limited_response,
        ),
        success_response,
    ]

    with patch("products.management.commands.parse_wb_async.asyncio.sleep", new=AsyncMock()) as sleep_mock:
        data = await command.fetch_page(client, "laptop", 1)

    assert data == {"data": {"products": []}}
    sleep_mock.assert_awaited_once_with(1)


@pytest.mark.asyncio
async def test_fetch_page_raises_after_max_retries_on_429(command):
    rate_limited_response = Mock()
    rate_limited_response.status_code = 429
    client = AsyncMock()
    client.get.side_effect = [
        httpx.HTTPStatusError(
            "429 Too Many Requests",
            request=Mock(),
            response=rate_limited_response,
        )
        for _ in range(MAX_RETRIES)
    ]

    with patch("products.management.commands.parse_wb_async.asyncio.sleep", new=AsyncMock()) as sleep_mock:
        with pytest.raises(CommandError, match="Failed to fetch page 2: HTTP 429"):
            await command.fetch_page(client, "laptop", 2)

    assert sleep_mock.await_count == MAX_RETRIES - 1


@pytest.mark.django_db
def test_save_products_creates_only_new_products(command):
    Product.objects.create(
        nm_id=1001,
        name="Existing",
        price=Decimal("10.00"),
        discounted_price=Decimal("9.00"),
        rating=4.0,
        reviews_count=5,
    )

    created_count = Command.save_products.__wrapped__(
        command,
        [
            {
                "id": 1001,
                "name": "Existing",
                "priceU": 1000,
                "salePriceU": 900,
                "reviewRating": 4.0,
                "feedbacks": 5,
            },
            {
                "id": 1002,
                "name": "New product",
                "priceU": 12345,
                "salePriceU": 10000,
                "reviewRating": 4.8,
                "feedbacks": 42,
            },
        ]
    )

    assert created_count == 1
    created = Product.objects.get(nm_id=1002)
    assert created.price == Decimal("123.45")
    assert created.discounted_price == Decimal("100.00")
    assert created.rating == 4.8
    assert created.reviews_count == 42


@pytest.mark.asyncio
async def test_parse_all_pages_aggregates_saved_counts_sequentially(command):
    with patch.object(
        command,
        "fetch_page",
        new=AsyncMock(
            side_effect=[
                {"data": {"products": [{"id": 1}, {"id": 2}]}},
                {"data": {"products": [{"id": 3}]}},
                {"data": {"products": []}},
            ]
        ),
    ), patch.object(
        command,
        "save_products",
        new=AsyncMock(side_effect=[2, 1, 0]),
    ) as save_products, patch(
        "products.management.commands.parse_wb_async.asyncio.sleep",
        new=AsyncMock(),
    ) as sleep_mock:
        await command.parse_all_pages("phone", 3)

    output = command.stdout.getvalue()
    assert save_products.await_count == 3
    assert "Page 1: saved 2 products" in output
    assert "Page 2: saved 1 products" in output
    assert "Page 3: saved 0 products" in output
    assert "Total saved products: 3" in output
    assert sleep_mock.await_count == 2


def test_handle_runs_async_parse_with_passed_arguments(command):
    with patch(
        "products.management.commands.parse_wb_async.asyncio.run",
        side_effect=lambda coro: coro.close(),
    ) as run_mock, patch.object(
        command, "parse_all_pages", new=AsyncMock()
    ):
        command.handle(query="phone", pages=4)

    run_mock.assert_called_once()
    assert "Async fetching products for query: 'phone' (4 pages)" in command.stdout.getvalue()
