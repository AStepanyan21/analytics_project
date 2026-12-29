from decimal import Decimal
from itertools import count

import pytest
from rest_framework.test import APIClient

from products.models import Product


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def product_factory(db):
    ids = count(1000)

    def create_product(**overrides):
        defaults = {
            "nm_id": next(ids),
            "name": "Sample product",
            "price": Decimal("1200.00"),
            "discounted_price": Decimal("999.99"),
            "rating": 4.2,
            "reviews_count": 12,
        }
        defaults.update(overrides)
        return Product.objects.create(**defaults)

    return create_product
