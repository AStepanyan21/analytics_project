import argparse
import asyncio

from django.core.management.base import BaseCommand, CommandError

from products.services.wildberries import parse_query


def positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


class Command(BaseCommand):
    help = "Fetch products from Wildberries search and upsert them into the DB"

    def add_arguments(self, parser):
        parser.add_argument("query", type=str, help="Search query, e.g. 'ноутбук'")
        parser.add_argument(
            "--pages", type=positive_int, default=3, help="Pages to fetch (default 3)"
        )
        parser.add_argument(
            "--concurrency",
            type=positive_int,
            default=3,
            help="Max parallel requests to WB (default 3)",
        )

    def handle(self, *args, **options):
        query = options["query"].strip()
        if not query:
            raise CommandError("Query must not be empty")
        pages = options["pages"]

        self.stdout.write(f"Fetching '{query}' from Wildberries ({pages} pages)...")
        result = asyncio.run(
            parse_query(query, pages, concurrency=options["concurrency"])
        )

        if result.failed_pages and len(result.failed_pages) == pages:
            raise CommandError("All pages failed to load, nothing was saved")

        self.stdout.write(
            self.style.SUCCESS(
                f"Done: {result.created} created, {result.updated} updated, "
                f"{result.skipped} skipped"
            )
        )
        if result.failed_pages:
            failed = ", ".join(map(str, result.failed_pages))
            self.stderr.write(self.style.WARNING(f"Failed pages: {failed}"))
