"""Wildberries search client and product parsing/persistence."""

import asyncio
import logging
from dataclasses import asdict, dataclass, field
from decimal import Decimal
from typing import Any

import httpx
from asgiref.sync import sync_to_async
from django.conf import settings
from django.db import transaction

from products.models import Product

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
    ),
    "Accept": "application/json",
    "Origin": "https://www.wildberries.ru",
    "Referer": "https://www.wildberries.ru/",
}
RETRYABLE_STATUSES = {429, 500, 502, 503, 504}
NAME_MAX_LENGTH = Product._meta.get_field("name").max_length or 255


class WildberriesError(Exception):
    """Raised when a search page cannot be fetched."""


@dataclass(frozen=True)
class ProductData:
    nm_id: int
    name: str
    price: Decimal
    discounted_price: Decimal
    rating: float
    reviews_count: int


@dataclass
class ParseResult:
    created: int = 0
    updated: int = 0
    skipped: int = 0
    failed_pages: list[int] = field(default_factory=list)

    @property
    def saved(self) -> int:
        return self.created + self.updated


def _kopecks_to_rub(value: Any) -> Decimal:
    return (Decimal(int(value)) / 100).quantize(Decimal("0.01"))


def _extract_prices(raw: dict[str, Any]) -> tuple[Decimal, Decimal] | None:
    # Legacy response format: prices in kopecks on the product itself.
    if "priceU" in raw:
        price = _kopecks_to_rub(raw["priceU"])
        sale = _kopecks_to_rub(raw.get("salePriceU", raw["priceU"]))
        return price, sale
    # Newer format: prices per size, in kopecks.
    for size in raw.get("sizes") or []:
        price_info = size.get("price") or {}
        if "basic" in price_info:
            price = _kopecks_to_rub(price_info["basic"])
            sale = _kopecks_to_rub(price_info.get("product", price_info["basic"]))
            return price, sale
    return None


def parse_product(raw: dict[str, Any]) -> ProductData | None:
    """Map one product of the WB search response; return None if it is unusable."""
    try:
        nm_id = int(raw["id"])
        prices = _extract_prices(raw)
    except (KeyError, TypeError, ValueError):
        return None
    if prices is None:
        return None

    price, discounted_price = prices
    rating = raw.get("reviewRating", raw.get("rating")) or 0
    return ProductData(
        nm_id=nm_id,
        name=(raw.get("name") or "").strip()[:NAME_MAX_LENGTH],
        price=price,
        discounted_price=min(discounted_price, price),
        rating=max(0.0, min(float(rating), 5.0)),
        reviews_count=max(0, int(raw.get("feedbacks") or 0)),
    )


def extract_products(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Products live under `data.products` (old API) or `products` (new API)."""
    data = payload.get("data")
    if isinstance(data, dict) and "products" in data:
        return data.get("products") or []
    return payload.get("products") or []


class WildberriesClient:
    def __init__(
        self,
        client: httpx.AsyncClient,
        *,
        base_url: str | None = None,
        max_retries: int | None = None,
        backoff: float | None = None,
    ) -> None:
        self.client = client
        self.base_url = base_url or settings.WB_SEARCH_URL
        self.max_retries = max_retries or settings.WB_MAX_RETRIES
        self.backoff = settings.WB_RETRY_BACKOFF if backoff is None else backoff

    def _params(self, query: str, page: int) -> dict[str, str | int]:
        return {
            "ab_testing": "false",
            "appType": 1,
            "curr": "rub",
            "dest": settings.WB_DEST,
            "query": query,
            "page": page,
            "resultset": "catalog",
            "sort": "popular",
            "spp": 30,
        }

    async def search_page(self, query: str, page: int) -> list[dict[str, Any]]:
        for attempt in range(1, self.max_retries + 1):
            try:
                response = await self.client.get(
                    self.base_url,
                    params=self._params(query, page),
                    headers=HEADERS,
                    timeout=settings.WB_REQUEST_TIMEOUT,
                )
                response.raise_for_status()
                return extract_products(response.json())
            except httpx.HTTPStatusError as exc:
                status = exc.response.status_code
                retryable = status in RETRYABLE_STATUSES
                error: Exception = exc
                reason = f"HTTP {status}"
            except (httpx.TransportError, ValueError) as exc:
                retryable = True
                error = exc
                reason = str(exc) or exc.__class__.__name__

            logger.warning(
                "WB page %s, attempt %s/%s failed: %s",
                page,
                attempt,
                self.max_retries,
                reason,
            )
            if not retryable or attempt == self.max_retries:
                raise WildberriesError(
                    f"Failed to fetch page {page}: {reason}"
                ) from error
            await asyncio.sleep(self.backoff * 2 ** (attempt - 1))
        raise AssertionError("unreachable")


UPDATE_FIELDS = ["name", "price", "discounted_price", "rating", "reviews_count"]


def save_products(items: list[ProductData]) -> tuple[int, int]:
    """Insert new products and refresh existing ones. Returns (created, updated)."""
    unique = {item.nm_id: item for item in items}
    if not unique:
        return 0, 0

    with transaction.atomic():
        existing = set(
            Product.objects.filter(nm_id__in=unique).values_list("nm_id", flat=True)
        )
        Product.objects.bulk_create(
            [Product(**asdict(item)) for item in unique.values()],
            update_conflicts=True,
            unique_fields=["nm_id"],
            update_fields=[*UPDATE_FIELDS, "updated_at"],
        )
    return len(unique) - len(existing), len(existing)


async def parse_query(
    query: str,
    pages: int,
    *,
    concurrency: int = 3,
    client: httpx.AsyncClient | None = None,
) -> ParseResult:
    """Fetch `pages` search pages concurrently and upsert products into the DB."""
    result = ParseResult()
    semaphore = asyncio.Semaphore(concurrency)
    save = sync_to_async(save_products, thread_sensitive=True)

    async def handle_page(wb: WildberriesClient, page: int) -> None:
        async with semaphore:
            try:
                raw_products = await wb.search_page(query, page)
            except WildberriesError as exc:
                logger.error("%s", exc)
                result.failed_pages.append(page)
                return
        parsed = [parse_product(raw) for raw in raw_products]
        valid = [item for item in parsed if item is not None]
        result.skipped += len(parsed) - len(valid)
        created, updated = await save(valid)
        result.created += created
        result.updated += updated
        logger.info(
            "Page %s: %s created, %s updated, %s skipped",
            page,
            created,
            updated,
            len(parsed) - len(valid),
        )

    async def run(http: httpx.AsyncClient) -> None:
        wb = WildberriesClient(http)
        await asyncio.gather(*(handle_page(wb, page) for page in range(1, pages + 1)))

    if client is not None:
        await run(client)
    else:
        async with httpx.AsyncClient() as http:
            await run(http)

    result.failed_pages.sort()
    return result
