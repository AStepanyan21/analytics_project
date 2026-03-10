from urllib.parse import parse_qs, urlparse

import pytest
from django.core.management import call_command
from django.urls import reverse
from rest_framework.test import APIClient

from products.models import Product


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class FakeAsyncClient:
    def __init__(self, payload_by_page):
        self.payload_by_page = payload_by_page

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def get(self, url, headers=None, timeout=None):
        page = int(parse_qs(urlparse(url).query)["page"][0])
        return FakeResponse(self.payload_by_page[page])


@pytest.fixture
def api_client():
    return APIClient()


@pytest.mark.django_db(transaction=True)
def test_parse_command_persists_products_and_skips_duplicates(monkeypatch):
    payload_by_page = {
        1: {
            "data": {
                "products": [
                    {
                        "id": 101,
                        "name": "Phone A",
                        "priceU": 150000,
                        "salePriceU": 120000,
                        "reviewRating": 4.7,
                        "feedbacks": 320,
                    },
                    {
                        "id": 102,
                        "name": "Phone B",
                        "priceU": 90000,
                        "salePriceU": 85000,
                        "reviewRating": 4.1,
                        "feedbacks": 120,
                    },
                ]
            }
        },
        2: {
            "data": {
                "products": [
                    {
                        "id": 101,
                        "name": "Phone A duplicate",
                        "priceU": 150000,
                        "salePriceU": 120000,
                        "reviewRating": 4.7,
                        "feedbacks": 320,
                    },
                    {
                        "id": 103,
                        "name": "Phone C",
                        "priceU": 210000,
                        "salePriceU": 180000,
                        "reviewRating": 4.9,
                        "feedbacks": 560,
                    },
                ]
            }
        },
    }

    monkeypatch.setattr(
        "products.management.commands.parse_wb_async.httpx.AsyncClient",
        lambda: FakeAsyncClient(payload_by_page),
    )

    call_command("parse_wb_async", "smartphone", pages=2)

    products = list(Product.objects.order_by("nm_id").values_list("nm_id", "name"))
    assert products == [
        (101, "Phone A"),
        (102, "Phone B"),
        (103, "Phone C"),
    ]
    assert Product.objects.get(nm_id=103).discounted_price == 1800


@pytest.mark.django_db
def test_products_api_returns_filtered_and_ordered_parsed_data(api_client):
    Product.objects.bulk_create(
        [
            Product(
                nm_id=201,
                name="Budget phone",
                price=700.00,
                discounted_price=650.00,
                rating=4.0,
                reviews_count=80,
            ),
            Product(
                nm_id=202,
                name="Flagship phone",
                price=2500.00,
                discounted_price=2100.00,
                rating=4.9,
                reviews_count=540,
            ),
            Product(
                nm_id=203,
                name="Midrange phone",
                price=1400.00,
                discounted_price=1190.00,
                rating=4.5,
                reviews_count=260,
            ),
        ]
    )

    response = api_client.get(
        reverse("product-list"),
        {
            "rating__gte": 4.5,
            "reviews_count__gte": 200,
            "ordering": "-price",
            "limit": 1,
            "offset": 0,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] == 2
    assert payload["next"] is not None
    assert payload["previous"] is None
    assert [item["nm_id"] for item in payload["results"]] == [202]
    assert payload["results"][0]["name"] == "Flagship phone"
