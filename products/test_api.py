from decimal import Decimal

import pytest
from django.urls import reverse

LIST_URL = reverse("product-list")
STATS_URL = reverse("product-stats")


@pytest.fixture
def sample_products(product_factory):
    return [
        product_factory(
            name="Product A",
            price=1000,
            discounted_price=800,
            rating=4.5,
            reviews_count=50,
        ),
        product_factory(
            name="Product B",
            price=2000,
            discounted_price=1800,
            rating=3.5,
            reviews_count=150,
        ),
        product_factory(
            name="Product C",
            price=3000,
            discounted_price=2700,
            rating=5.0,
            reviews_count=10,
        ),
    ]


def names(response):
    return [item["name"] for item in response.json()["results"]]


def test_list_returns_paginated_products(api_client, sample_products):
    response = api_client.get(LIST_URL)

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 3
    assert set(body) == {"count", "next", "previous", "results"}


def test_list_item_contains_discount_and_wb_link(api_client, sample_products):
    response = api_client.get(LIST_URL, {"search": "Product A"})

    item = response.json()["results"][0]
    assert item["discount_percent"] == "20.00"
    assert item["wb_url"] == (
        f"https://www.wildberries.ru/catalog/{item['nm_id']}/detail.aspx"
    )


@pytest.mark.parametrize(
    "params, expected",
    [
        ({"min_rating": 4.0}, {"Product A", "Product C"}),
        ({"min_price": 1500, "max_price": 2500}, {"Product B"}),
        ({"min_reviews": 50}, {"Product A", "Product B"}),
        ({"min_price": 1000, "min_rating": 4.6}, {"Product C"}),
        ({"search": "product b"}, {"Product B"}),
    ],
)
def test_list_filters(api_client, sample_products, params, expected):
    response = api_client.get(LIST_URL, params)

    assert response.status_code == 200
    assert set(names(response)) == expected


def test_list_rejects_invalid_filter_value(api_client, sample_products):
    response = api_client.get(LIST_URL, {"min_price": "abc"})

    assert response.status_code == 400


@pytest.mark.parametrize(
    "ordering, expected",
    [
        ("price", ["Product A", "Product B", "Product C"]),
        ("-rating", ["Product C", "Product A", "Product B"]),
        ("-discount_percent", ["Product A", "Product B", "Product C"]),
        ("name", ["Product A", "Product B", "Product C"]),
    ],
)
def test_list_ordering(api_client, sample_products, ordering, expected):
    response = api_client.get(LIST_URL, {"ordering": ordering})

    assert names(response) == expected


def test_list_limit_is_capped(api_client, product_factory):
    for _ in range(105):
        product_factory()

    response = api_client.get(LIST_URL, {"limit": 1000})

    assert len(response.json()["results"]) == 100


def test_retrieve_product(api_client, sample_products):
    product = sample_products[0]

    response = api_client.get(reverse("product-detail", args=[product.pk]))

    assert response.status_code == 200
    assert response.json()["nm_id"] == product.nm_id


def test_api_is_read_only(api_client, sample_products):
    response = api_client.post(LIST_URL, {"name": "x"})

    assert response.status_code == 405


def test_stats_respects_filters(api_client, sample_products):
    response = api_client.get(STATS_URL, {"min_rating": 4.0})

    assert response.status_code == 200
    body = response.json()
    assert body["summary"]["count"] == 2
    assert Decimal(body["summary"]["avg_price"]) == Decimal("2000.00")
    assert body["summary"]["avg_rating"] == 4.75
    # price bounds ignore filters so the UI slider keeps its full range
    assert body["price_bounds"] == {"min": "1000.00", "max": "3000.00"}
    assert sum(b["count"] for b in body["price_histogram"]) == 2
    assert [r["rating"] for r in body["discount_by_rating"]] == [4.5, 5.0]


def test_stats_on_empty_database(api_client, db):
    response = api_client.get(STATS_URL)

    assert response.status_code == 200
    body = response.json()
    assert body["summary"]["count"] == 0
    assert body["summary"]["avg_price"] is None
    assert body["price_bounds"] == {"min": None, "max": None}
    assert body["price_histogram"] == []
    assert body["discount_by_rating"] == []


def test_openapi_schema_is_generated(api_client, db):
    response = api_client.get(reverse("schema"))

    assert response.status_code == 200
    assert b"/api/products/stats/" in response.content
