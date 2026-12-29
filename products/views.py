from typing import cast

from django.shortcuts import render
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.request import Request
from rest_framework.response import Response

from .filters import ProductFilter
from .models import Product, ProductQuerySet
from .serializers import ProductSerializer, ProductStatsSerializer
from .services.stats import product_stats


def index(request):
    return render(request, "products/index.html")


@extend_schema_view(
    list=extend_schema(summary="List products with filters, search and ordering"),
    retrieve=extend_schema(summary="Get a single product"),
)
class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.with_discount()
    serializer_class = ProductSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = ProductFilter
    search_fields = ["name"]
    ordering_fields = [
        "name",
        "price",
        "discounted_price",
        "discount_percent",
        "rating",
        "reviews_count",
        "created_at",
    ]

    @extend_schema(
        summary="Aggregated stats for charts (same filters as the list)",
        responses=ProductStatsSerializer,
    )
    @action(detail=False, methods=["get"], pagination_class=None)
    def stats(self, request: Request) -> Response:
        # Ordering does not matter for aggregates; apply only filters and search.
        queryset = Product.objects.all()
        for backend in (DjangoFilterBackend, SearchFilter):
            queryset = cast(
                ProductQuerySet, backend().filter_queryset(request, queryset, self)
            )
        serializer = ProductStatsSerializer(product_stats(queryset))
        return Response(serializer.data)
