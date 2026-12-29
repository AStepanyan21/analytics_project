import random
from decimal import Decimal

from django.core.management.base import BaseCommand

from products.models import Product

# Demo products use their own nm_id range so they never clash with real WB ids
# and can be removed with --clear without touching parsed data.
DEMO_NM_ID_START = 990_000_000
DEMO_NM_ID_END = 991_000_000

CATALOG = [
    # (name template, brands, models, min price, max price)
    (
        "Ноутбук {brand} {model}",
        ["ASUS", "Lenovo", "HP", "Acer", "MSI", "Huawei"],
        [
            "VivoBook 15",
            "IdeaPad 3",
            "ThinkBook 14",
            "Aspire 5",
            "Modern 14",
            "MateBook D16",
        ],
        32000,
        180000,
    ),
    (
        "Смартфон {brand} {model}",
        ["Xiaomi", "Samsung", "realme", "POCO", "HONOR", "TECNO"],
        ["Redmi Note 13", "Galaxy A55", "12 Pro", "X6 Pro", "X9b", "Spark 20"],
        9000,
        95000,
    ),
    (
        "Наушники беспроводные {brand} {model}",
        ["JBL", "Sony", "Xiaomi", "Huawei", "Marshall", "Samsung"],
        [
            "Tune 520BT",
            "WH-1000XM5",
            "Buds 5",
            "FreeBuds 6i",
            "Major V",
            "Galaxy Buds3",
        ],
        1200,
        38000,
    ),
    (
        "Монитор {brand} {model}",
        ["Samsung", "LG", "AOC", "Xiaomi", "Philips"],
        ['27" IPS 165 Гц', '24" FHD 100 Гц', '32" 4K', '27" QHD 180 Гц'],
        8500,
        65000,
    ),
    (
        "Клавиатура механическая {brand} {model}",
        ["Logitech", "Redragon", "ARDOR", "Keychron", "HyperX"],
        ["G413", "Kumara", "Gaming Blade", "K8 Pro", "Alloy Origins"],
        1500,
        16000,
    ),
    (
        "Пылесос вертикальный {brand} {model}",
        ["Dreame", "Dyson", "Xiaomi", "Tefal", "Kitfort"],
        ["T20 Pro", "V12 Detect", "G11", "X-Force 9.60", "KT-5170"],
        4500,
        70000,
    ),
]

RATINGS = [0, 3.8, 4.1, 4.3, 4.5, 4.6, 4.7, 4.8, 4.9, 5.0]
RATING_WEIGHTS = [6, 2, 4, 7, 12, 14, 18, 18, 14, 5]


def build_demo_products(count: int, seed: int) -> list[Product]:
    rng = random.Random(seed)
    products = []
    for i in range(count):
        template, brands, models, low, high = rng.choice(CATALOG)
        # Log-uniform prices: more cheap items than expensive ones, like on WB.
        price = Decimal(round(low * (high / low) ** rng.random(), -1))
        rating = rng.choices(RATINGS, RATING_WEIGHTS)[0]
        # Lower-rated items tend to get deeper discounts.
        base_discount = 0.45 - (rating / 5) * 0.25 if rating else 0.35
        discount = min(0.85, max(0.0, rng.gauss(base_discount, 0.12)))
        discounted = (price * Decimal(1 - discount)).quantize(Decimal("1"))
        reviews = 0 if rating == 0 else int(rng.paretovariate(1.2) * 15)
        products.append(
            Product(
                nm_id=DEMO_NM_ID_START + i,
                name=template.format(
                    brand=rng.choice(brands), model=rng.choice(models)
                ),
                price=price,
                discounted_price=discounted,
                rating=rating,
                reviews_count=min(reviews, 250_000),
            )
        )
    return products


class Command(BaseCommand):
    help = "Fill the DB with generated demo products (when WB is unreachable)"

    def add_arguments(self, parser):
        parser.add_argument("--count", type=int, default=300)
        parser.add_argument("--seed", type=int, default=42)
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Only delete previously generated demo products",
        )

    def handle(self, *args, **options):
        demo = Product.objects.filter(
            nm_id__gte=DEMO_NM_ID_START, nm_id__lt=DEMO_NM_ID_END
        )
        deleted, _ = demo.delete()
        if options["clear"]:
            self.stdout.write(self.style.SUCCESS(f"Deleted {deleted} demo products"))
            return

        count = max(0, min(options["count"], DEMO_NM_ID_END - DEMO_NM_ID_START))
        Product.objects.bulk_create(build_demo_products(count, options["seed"]))
        self.stdout.write(self.style.SUCCESS(f"Created {count} demo products"))
