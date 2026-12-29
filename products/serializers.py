from rest_framework import serializers

from .models import Product


class ProductSerializer(serializers.ModelSerializer):
    discount_percent = serializers.DecimalField(
        max_digits=6, decimal_places=2, read_only=True
    )
    wb_url = serializers.URLField(read_only=True)

    class Meta:
        model = Product
        fields = [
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
        ]


class RangeSerializer(serializers.Serializer):
    min = serializers.DecimalField(max_digits=10, decimal_places=2, allow_null=True)
    max = serializers.DecimalField(max_digits=10, decimal_places=2, allow_null=True)


class SummarySerializer(serializers.Serializer):
    count = serializers.IntegerField()
    avg_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, allow_null=True
    )
    avg_discounted_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, allow_null=True
    )
    avg_discount_percent = serializers.DecimalField(
        max_digits=6, decimal_places=2, allow_null=True
    )
    avg_rating = serializers.FloatField(allow_null=True)


class HistogramBinSerializer(serializers.Serializer):
    range_start = serializers.DecimalField(max_digits=10, decimal_places=2)
    range_end = serializers.DecimalField(max_digits=10, decimal_places=2)
    count = serializers.IntegerField()


class RatingDiscountSerializer(serializers.Serializer):
    rating = serializers.FloatField()
    avg_discount_percent = serializers.DecimalField(max_digits=6, decimal_places=2)
    count = serializers.IntegerField()


class ProductStatsSerializer(serializers.Serializer):
    summary = SummarySerializer()
    price_bounds = RangeSerializer(
        help_text="Min/max price over all products, ignoring filters"
    )
    price_histogram = HistogramBinSerializer(many=True)
    discount_by_rating = RatingDiscountSerializer(many=True)
