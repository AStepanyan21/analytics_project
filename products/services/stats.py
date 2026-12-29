"""Aggregations for the dashboard charts, computed in the database."""

import math
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from django.db.models import Avg, Count, DecimalField, F, Max, Min, Q, Value
from django.db.models.functions import Floor, Round

from products.models import Product, ProductQuerySet

DEFAULT_HISTOGRAM_BINS = 10
TWO_PLACES = Decimal("0.01")


def _quantize(value: Any) -> Decimal | None:
    if value is None:
        return None
    return Decimal(str(value)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def nice_step(span: Decimal, bins: int) -> Decimal:
    """Round the raw bin width up to 1, 2, 2.5 or 5 times a power of ten."""
    raw = span / bins
    if raw <= 0:
        return Decimal("1")
    magnitude = Decimal(10) ** math.floor(math.log10(raw))
    for factor in (Decimal("1"), Decimal("2"), Decimal("2.5"), Decimal("5")):
        if factor * magnitude >= raw:
            return factor * magnitude
    return Decimal(10) * magnitude


def price_histogram(
    queryset: ProductQuerySet, bins: int = DEFAULT_HISTOGRAM_BINS
) -> list[dict[str, Any]]:
    bounds = queryset.aggregate(min=Min("price"), max=Max("price"))
    low, high = bounds["min"], bounds["max"]
    if low is None or high is None:
        return []

    step = nice_step(high - low, bins)
    start = (low // step) * step
    bins_count = int((high - start) // step) + 1

    bucket_expr = Floor(
        (F("price") - Value(start)) / Value(step),
        output_field=DecimalField(max_digits=10, decimal_places=0),
    )
    counts = {
        int(row["bucket"]): row["count"]
        for row in queryset.order_by()
        .annotate(bucket=bucket_expr)
        .values("bucket")
        .annotate(count=Count("id"))
    }
    return [
        {
            "range_start": _quantize(start + step * i),
            "range_end": _quantize(start + step * (i + 1)),
            "count": counts.get(i, 0),
        }
        for i in range(bins_count)
    ]


def discount_by_rating(queryset: ProductQuerySet) -> list[dict[str, Any]]:
    """Average discount per rating value; unrated products (rating 0) are skipped."""
    rows = (
        queryset.with_discount()
        .filter(rating__gt=0)
        .order_by()
        .annotate(rating_bucket=Round("rating", 1))
        .values("rating_bucket")
        .annotate(avg_discount=Avg("discount_percent"), count=Count("id"))
        .order_by("rating_bucket")
    )
    return [
        {
            "rating": float(row["rating_bucket"]),
            "avg_discount_percent": _quantize(row["avg_discount"]),
            "count": row["count"],
        }
        for row in rows
    ]


def summary(queryset: ProductQuerySet) -> dict[str, Any]:
    data = queryset.with_discount().aggregate(
        count=Count("id"),
        avg_price=Avg("price"),
        avg_discounted_price=Avg("discounted_price"),
        avg_discount_percent=Avg("discount_percent"),
        # unrated products (rating 0) would drag the average down
        avg_rating=Avg("rating", filter=Q(rating__gt=0)),
    )
    return {
        "count": data["count"],
        "avg_price": _quantize(data["avg_price"]),
        "avg_discounted_price": _quantize(data["avg_discounted_price"]),
        "avg_discount_percent": _quantize(data["avg_discount_percent"]),
        "avg_rating": (
            round(data["avg_rating"], 2) if data["avg_rating"] is not None else None
        ),
    }


def product_stats(queryset: ProductQuerySet) -> dict[str, Any]:
    bounds = Product.objects.aggregate(min=Min("price"), max=Max("price"))
    return {
        "summary": summary(queryset),
        "price_bounds": {"min": bounds["min"], "max": bounds["max"]},
        "price_histogram": price_histogram(queryset),
        "discount_by_rating": discount_by_rating(queryset),
    }
