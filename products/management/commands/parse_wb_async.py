import asyncio
import logging
from asgiref.sync import sync_to_async
import httpx
from django.core.management.base import BaseCommand, CommandError
from products.models import Product

logger = logging.getLogger(__name__)
logging.basicConfig(
    filename="parse_wb_async.log",
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

HEADERS = {"User-Agent": "Mozilla/5.0"}
REQUEST_DELAY_SECONDS = 1
MAX_RETRIES = 3
BASE_URL = (
    "https://search.wb.ru/exactmatch/ru/common/v4/search"
    "?ab_testing=false&appType=1&curr=rub&dest=-1257786"
    "&query={query}&page={page}&resultset=catalog&sort=popular&spp=30"
)


class Command(BaseCommand):
    help = "Async parse Wildberries products by search query"

    def add_arguments(self, parser):
        parser.add_argument("query", type=str, help="Search keyword for Wildberries")
        parser.add_argument(
            "--pages", type=int, default=3, help="Number of pages to parse"
        )

    def handle(self, *args, **options):
        query = options["query"]
        pages = options["pages"]
        self.stdout.write(
            f"Async fetching products for query: '{query}' ({pages} pages)"
        )

        asyncio.run(self.parse_all_pages(query, pages))

    async def fetch_page(self, client: httpx.AsyncClient, query: str, page: int):
        url = BASE_URL.format(query=query, page=page)
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                response = await client.get(url, headers=HEADERS, timeout=10)
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as exc:
                status_code = exc.response.status_code
                logger.error(
                    "Failed to fetch page %s on attempt %s/%s: HTTP %s",
                    page,
                    attempt,
                    MAX_RETRIES,
                    status_code,
                )
                if status_code != 429 or attempt == MAX_RETRIES:
                    raise CommandError(
                        f"Failed to fetch page {page}: HTTP {status_code}"
                    ) from exc
                await asyncio.sleep(REQUEST_DELAY_SECONDS * attempt)
            except httpx.HTTPError as exc:
                logger.error(
                    "Failed to fetch page %s on attempt %s/%s: %s",
                    page,
                    attempt,
                    MAX_RETRIES,
                    exc,
                )
                if attempt == MAX_RETRIES:
                    raise CommandError(f"Failed to fetch page {page}: {exc}") from exc
                await asyncio.sleep(REQUEST_DELAY_SECONDS * attempt)

    @sync_to_async
    def save_products(self, products_data):
        objs = []
        created_count = 0
        for item in products_data:
            nm_id = item.get("id")
            if Product.objects.filter(nm_id=nm_id).exists():
                continue
            obj = Product(
                nm_id=nm_id,
                name=item.get("name", ""),
                price=item.get("priceU", 0) / 100,
                discounted_price=item.get("salePriceU", 0) / 100,
                rating=item.get("reviewRating", 0.0),
                reviews_count=item.get("feedbacks", 0),
            )
            objs.append(obj)
        if objs:
            Product.objects.bulk_create(objs)
            created_count = len(objs)
        return created_count

    async def parse_all_pages(self, query: str, pages: int):
        async with httpx.AsyncClient() as client:
            total_saved = 0
            for page in range(1, pages + 1):
                if page > 1:
                    await asyncio.sleep(REQUEST_DELAY_SECONDS)

                data = await self.fetch_page(client, query, page)
                products = data.get("data", {}).get("products", [])
                saved = await self.save_products(products)
                total_saved += saved
                self.stdout.write(
                    self.style.SUCCESS(f"Page {page}: saved {saved} products")
                )

        self.stdout.write(self.style.SUCCESS(f"Total saved products: {total_saved}"))
        logger.info(f"Async parsing done. Query: {query}, Total saved: {total_saved}")

    async def run_parse(self, query: str, pages: int):
        return await self.parse_all_pages(query, pages)
