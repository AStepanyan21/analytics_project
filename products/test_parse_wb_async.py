from decimal import Decimal
from io import StringIO
from unittest.mock import AsyncMock, Mock, patch

import httpx
import pytest

from products.management.commands.parse_wb_async import BASE_URL, Command, HEADERS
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

    data = await command.fetch_page(client, "laptop", 1)

    assert data is None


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
async def test_parse_all_pages_aggregates_saved_counts_and_skips_empty_pages(command):
    with patch.object(
        command,
        "fetch_page",
        new=AsyncMock(
            side_effect=[
                {"data": {"products": [{"id": 1}, {"id": 2}]}},
                None,
                {"data": {"products": [{"id": 3}]}}
            ]
        ),
    ), patch.object(
        command,
        "save_products",
        new=AsyncMock(side_effect=[2, 1]),
    ) as save_products:
        await command.parse_all_pages("phone", 3)

    output = command.stdout.getvalue()
    assert save_products.await_count == 2
    assert "Page 1: saved 2 products" in output
    assert "No data on page 2" in output
    assert "Page 3: saved 1 products" in output
    assert "Total saved products: 3" in output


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
