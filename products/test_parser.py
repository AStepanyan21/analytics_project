from decimal import Decimal
from io import StringIO

import httpx
import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from products.models import Product
from products.services import wildberries
from products.services.wildberries import (
    WildberriesClient,
    WildberriesError,
    extract_products,
    parse_product,
    parse_query,
    save_products,
)


def legacy_item(nm_id, name="Phone", price=150000, sale=120000, rating=4.7, fb=10):
    return {
        "id": nm_id,
        "name": name,
        "priceU": price,
        "salePriceU": sale,
        "reviewRating": rating,
        "feedbacks": fb,
    }


def make_transport(handler):
    calls = []

    def wrapped(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return handler(request)

    return httpx.MockTransport(wrapped), calls


def by_page(payload_by_page):
    def handler(request):
        page = int(request.url.params["page"])
        return httpx.Response(200, json=payload_by_page.get(page, {}))

    return handler


# --- parse_product / extract_products -------------------------------------


def test_parse_product_legacy_format_converts_kopecks():
    item = parse_product(legacy_item(1, price=150050, sale=99900))

    assert item is not None
    assert item.price == Decimal("1500.50")
    assert item.discounted_price == Decimal("999.00")
    assert item.rating == 4.7
    assert item.reviews_count == 10


def test_parse_product_new_format_reads_sizes_price():
    raw = {
        "id": 7,
        "name": "  Laptop  ",
        "sizes": [{"price": {"basic": 5000000, "product": 4200000}}],
        "reviewRating": 4.9,
        "feedbacks": 3,
    }

    item = parse_product(raw)

    assert item is not None
    assert item.name == "Laptop"
    assert item.price == Decimal("50000.00")
    assert item.discounted_price == Decimal("42000.00")


@pytest.mark.parametrize(
    "raw",
    [
        {"name": "no id", "priceU": 100},
        {"id": "abc", "priceU": 100},
        {"id": 1, "name": "no price"},
        {"id": 1, "sizes": [{}]},
    ],
)
def test_parse_product_returns_none_for_unusable_items(raw):
    assert parse_product(raw) is None


def test_parse_product_normalizes_out_of_range_values():
    item = parse_product(
        {**legacy_item(1, price=1000, sale=5000, rating=7), "feedbacks": None}
    )

    assert item is not None
    assert item.discounted_price == item.price
    assert item.rating == 5.0
    assert item.reviews_count == 0


def test_parse_product_truncates_long_names():
    item = parse_product(legacy_item(1, name="x" * 1000))

    assert item is not None
    assert len(item.name) == 255


@pytest.mark.parametrize(
    "payload, expected",
    [
        ({"data": {"products": [{"id": 1}]}}, [{"id": 1}]),
        ({"products": [{"id": 2}]}, [{"id": 2}]),
        ({"data": {}}, []),
        ({}, []),
    ],
)
def test_extract_products_supports_both_response_shapes(payload, expected):
    assert extract_products(payload) == expected


# --- WildberriesClient ----------------------------------------------------


@pytest.mark.asyncio
async def test_client_sends_encoded_query_params():
    transport, calls = make_transport(lambda r: httpx.Response(200, json={}))

    async with httpx.AsyncClient(transport=transport) as http:
        await WildberriesClient(http).search_page("ноутбук игровой", 2)

    params = calls[0].url.params
    assert params["query"] == "ноутбук игровой"
    assert params["page"] == "2"


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [429, 503])
async def test_client_retries_retryable_statuses(status):
    responses = iter(
        [httpx.Response(status), httpx.Response(200, json={"products": [{"id": 1}]})]
    )
    transport, calls = make_transport(lambda r: next(responses))

    async with httpx.AsyncClient(transport=transport) as http:
        products = await WildberriesClient(http, backoff=0).search_page("q", 1)

    assert products == [{"id": 1}]
    assert len(calls) == 2


@pytest.mark.asyncio
async def test_client_retries_transport_errors_then_gives_up():
    def handler(request):
        raise httpx.ConnectError("boom")

    transport, calls = make_transport(handler)

    async with httpx.AsyncClient(transport=transport) as http:
        client = WildberriesClient(http, max_retries=3, backoff=0)
        with pytest.raises(WildberriesError, match="page 1: boom"):
            await client.search_page("q", 1)

    assert len(calls) == 3


@pytest.mark.asyncio
async def test_client_does_not_retry_client_errors():
    transport, calls = make_transport(lambda r: httpx.Response(404))

    async with httpx.AsyncClient(transport=transport) as http:
        with pytest.raises(WildberriesError, match="HTTP 404"):
            await WildberriesClient(http, backoff=0).search_page("q", 1)

    assert len(calls) == 1


@pytest.mark.asyncio
async def test_client_retries_invalid_json():
    responses = iter([httpx.Response(200, text="<html>"), httpx.Response(200, json={})])
    transport, calls = make_transport(lambda r: next(responses))

    async with httpx.AsyncClient(transport=transport) as http:
        assert await WildberriesClient(http, backoff=0).search_page("q", 1) == []

    assert len(calls) == 2


# --- persistence ----------------------------------------------------------


@pytest.mark.django_db
def test_save_products_inserts_and_updates_existing():
    first = parse_product(legacy_item(1, name="Old", sale=120000))
    assert first is not None
    assert save_products([first]) == (1, 0)
    created_at = Product.objects.get(nm_id=1).created_at

    updated = parse_product(legacy_item(1, name="New", sale=100000))
    other = parse_product(legacy_item(2))
    assert updated is not None and other is not None
    assert save_products([updated, other, other]) == (1, 1)

    product = Product.objects.get(nm_id=1)
    assert product.name == "New"
    assert product.discounted_price == Decimal("1000.00")
    assert product.created_at == created_at
    assert Product.objects.count() == 2


@pytest.mark.django_db
def test_save_products_with_empty_list():
    assert save_products([]) == (0, 0)


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_parse_query_saves_all_pages_and_reports_failures():
    def handler(request):
        page = int(request.url.params["page"])
        if page == 3:
            return httpx.Response(500)
        payloads = {
            1: {"data": {"products": [legacy_item(1), legacy_item(2), {"id": 9}]}},
            2: {"data": {"products": [legacy_item(2), legacy_item(3)]}},
        }
        return httpx.Response(200, json=payloads[page])

    transport, _ = make_transport(handler)
    async with httpx.AsyncClient(transport=transport) as http:
        result = await parse_query("q", 3, concurrency=1, client=http)

    assert result.created == 3
    assert result.updated == 1
    assert result.skipped == 1
    assert result.failed_pages == [3]
    assert await Product.objects.acount() == 3


# --- management command ---------------------------------------------------


@pytest.fixture
def fake_wb(monkeypatch):
    def install(handler):
        transport, calls = make_transport(handler)
        real_client = httpx.AsyncClient
        monkeypatch.setattr(
            wildberries.httpx,
            "AsyncClient",
            lambda *a, **kw: real_client(transport=transport),
        )
        return calls

    return install


@pytest.mark.django_db(transaction=True)
def test_command_persists_products(fake_wb):
    fake_wb(
        by_page(
            {
                1: {"data": {"products": [legacy_item(101), legacy_item(102)]}},
                2: {"data": {"products": [legacy_item(101), legacy_item(103)]}},
            }
        )
    )
    out = StringIO()

    call_command("parse_wb_async", "smartphone", pages=2, stdout=out)

    assert sorted(Product.objects.values_list("nm_id", flat=True)) == [101, 102, 103]
    assert "3 created, 1 updated, 0 skipped" in out.getvalue()


@pytest.mark.django_db(transaction=True)
def test_command_fails_when_all_pages_fail(fake_wb):
    fake_wb(lambda r: httpx.Response(403))

    with pytest.raises(CommandError, match="All pages failed"):
        call_command("parse_wb_async", "q", pages=2, stdout=StringIO())


def test_command_rejects_invalid_arguments():
    with pytest.raises(CommandError):
        call_command("parse_wb_async", "q", "--pages", "0")
    with pytest.raises(CommandError, match="empty"):
        call_command("parse_wb_async", "   ")


# --- demo data ------------------------------------------------------------


@pytest.mark.django_db
def test_seed_demo_is_idempotent_and_clearable(product_factory):
    real = product_factory(nm_id=1)

    call_command("seed_demo", count=50, stdout=StringIO())
    call_command("seed_demo", count=50, stdout=StringIO())
    assert Product.objects.count() == 51
    assert all(
        p.discounted_price <= p.price and 0 <= p.rating <= 5
        for p in Product.objects.all()
    )

    call_command("seed_demo", clear=True, stdout=StringIO())
    assert list(Product.objects.all()) == [real]
