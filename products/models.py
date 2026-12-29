from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Case, DecimalField, ExpressionWrapper, F, Value, When


class ProductQuerySet(models.QuerySet["Product"]):
    def with_discount(self) -> "ProductQuerySet":
        """Annotate each product with its discount in percent (0 when price is 0)."""
        return self.annotate(
            discount_percent=Case(
                When(
                    price__gt=0,
                    then=ExpressionWrapper(
                        (F("price") - F("discounted_price")) * 100 / F("price"),
                        output_field=DecimalField(max_digits=6, decimal_places=2),
                    ),
                ),
                default=Value(Decimal("0")),
                output_field=DecimalField(max_digits=6, decimal_places=2),
            )
        )


class Product(models.Model):
    nm_id = models.BigIntegerField("Артикул WB", unique=True)
    name = models.CharField("Название", max_length=255)
    price = models.DecimalField(
        "Цена", max_digits=10, decimal_places=2, validators=[MinValueValidator(0)]
    )
    discounted_price = models.DecimalField(
        "Цена со скидкой",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    rating = models.FloatField(
        "Рейтинг", validators=[MinValueValidator(0), MaxValueValidator(5)]
    )
    reviews_count = models.PositiveIntegerField("Количество отзывов")
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлён", auto_now=True)

    objects = ProductQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "товар"
        verbose_name_plural = "товары"
        indexes = [
            models.Index(fields=["price"]),
            models.Index(fields=["discounted_price"]),
            models.Index(fields=["rating"]),
            models.Index(fields=["reviews_count"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} - {self.discounted_price} ₽"

    @property
    def wb_url(self) -> str:
        return f"https://www.wildberries.ru/catalog/{self.nm_id}/detail.aspx"
