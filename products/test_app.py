from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse

from products.models import Product
from products.serializers import ProductSerializer


@pytest.mark.django_db
def test_product_string_representation(product_factory):
    product = product_factory(name="Laptop", discounted_price=Decimal("899.50"))

    assert str(product) == "Laptop - 899.50 ₽"


@pytest.mark.django_db
def test_product_default_ordering_is_newest_first(product_factory):
    older = product_factory(nm_id=1001, name="Older")
    newer = product_factory(nm_id=1002, name="Newer")

    products = list(Product.objects.all())

    assert products == [newer, older]


@pytest.mark.django_db
def test_product_serializer_contains_all_expected_fields(product_factory):
    product = product_factory()

    serializer = ProductSerializer(Product.objects.with_discount().get(pk=product.pk))

    assert set(serializer.data) == {
        "id",
        "nm_id",
        "name",
        "price",
        "discounted_price",
        "discount_percent",
        "rating",
        "reviews_count",
        "wb_url",
        "created_at",
        "updated_at",
    }


@pytest.mark.django_db
def test_index_view_renders_react_container():
    response = Client().get(reverse("react-index"))

    assert response.status_code == 200
    assert "products/index.html" in [template.name for template in response.templates]
    assert b'<div id="root"></div>' in response.content


@pytest.mark.django_db
def test_product_list_supports_ordering(api_client, product_factory):
    product_factory(nm_id=1001, name="Mid", price=Decimal("2000.00"))
    product_factory(nm_id=1002, name="Cheap", price=Decimal("1000.00"))
    product_factory(nm_id=1003, name="Expensive", price=Decimal("3000.00"))

    response = api_client.get(reverse("product-list"), {"ordering": "price"})

    assert response.status_code == 200
    prices = [Decimal(item["price"]) for item in response.json()["results"]]
    assert prices == [Decimal("1000.00"), Decimal("2000.00"), Decimal("3000.00")]
