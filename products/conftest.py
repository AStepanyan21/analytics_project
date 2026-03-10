import pytest

from products.models import Product


@pytest.fixture(autouse=True)
def clean_products_table(db):
    Product.objects.all().delete()
