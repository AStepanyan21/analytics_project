from django.contrib import admin

from .models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "nm_id",
        "name",
        "price",
        "discounted_price",
        "rating",
        "reviews_count",
        "updated_at",
    )
    search_fields = ("name", "nm_id")
    list_filter = ("created_at",)
    readonly_fields = ("created_at", "updated_at")
