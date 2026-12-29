from decimal import Decimal

import pytest

from products.models import Product
from products.services.stats import discount_by_rating, nice_step, price_histogram


@pytest.mark.parametrize(
    "span, bins, expected",
    [
        (Decimal("1000"), 10, Decimal("100")),
        (Decimal("4500"), 10, Decimal("500")),
        (Decimal("1800"), 10, Decimal("200")),
        (Decimal("2300"), 10, Decimal("250")),
        (Decimal("0"), 10, Decimal("1")),
    ],
)
def test_nice_step(span, bins, expected):
    assert nice_step(span, bins) == expected


@pytest.mark.django_db
def test_price_histogram_covers_all_products(product_factory):
    for price in [100, 150, 990, 1000, 4999, 5000]:
        product_factory(price=price, discounted_price=price)

    bins = price_histogram(Product.objects.all(), bins=10)

    assert bins[0]["range_start"] == Decimal("0.00")
    assert bins[-1]["range_end"] > Decimal("5000")
    assert sum(b["count"] for b in bins) == 6
    # bins are contiguous
    for left, right in zip(bins, bins[1:]):
        assert left["range_end"] == right["range_start"]


@pytest.mark.django_db
def test_price_histogram_single_price(product_factory):
    product_factory(price=500, discounted_price=500)
    product_factory(price=500, discounted_price=400)

    bins = price_histogram(Product.objects.all())

    assert len(bins) == 1
    assert bins[0]["count"] == 2


@pytest.mark.django_db
def test_discount_by_rating_averages_and_skips_unrated(product_factory):
    product_factory(price=1000, discounted_price=900, rating=4.5)  # 10%
    product_factory(price=1000, discounted_price=700, rating=4.5)  # 30%
    product_factory(price=1000, discounted_price=500, rating=4.8)  # 50%
    product_factory(price=1000, discounted_price=100, rating=0)  # unrated
    product_factory(price=0, discounted_price=0, rating=4.8)  # 0%, no div by zero

    rows = discount_by_rating(Product.objects.all())

    assert rows == [
        {"rating": 4.5, "avg_discount_percent": Decimal("20.00"), "count": 2},
        {"rating": 4.8, "avg_discount_percent": Decimal("25.00"), "count": 2},
    ]
