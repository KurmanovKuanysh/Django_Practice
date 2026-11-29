from datetime import timedelta
from typing import Any

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import connection
from django.db.models import Model, QuerySet
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from apps.blog.models import Post
from apps.blog.queries import QUERIES


User = get_user_model()

ROWS_TO_SHOW = 5
CHANGING_QUERIES = range(40, 45)  # 40–44 change the data

CATEGORY_SLUG = "python"
OTHER_CATEGORY_SLUG = "django"
SOURCE_CATEGORY_SLUG = "security"
TARGET_CATEGORY_SLUG = "devops"
TAG_SLUG = "orm"
OTHER_TAG_SLUG = "rest"
EMAIL_DOMAIN = "example.com"
LAST_DAYS = 30
BETWEEN_DAYS = 60
OLD_DRAFT_DAYS = 30
MIN_TAG_POSTS = 5
PAGE_NUMBER = 2
NEW_TAG_NAME = "Django ORM"
FULL_NAME_PART_LENGTH = 3


class Command(BaseCommand):
    help = "Run the ORM queries of Homework 3 and show their results."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--number", type=int, help="Run only this query (1–50)")
        parser.add_argument("--sql", action="store_true", help="Also print the SQL")

    def handle(self, *args: Any, **options: Any) -> None:
        number: int | None = options["number"]
        if number is not None and number not in QUERIES:
            raise CommandError(f"Query #{number} does not exist. Use 1–{len(QUERIES)}.")

        arguments: dict[int, dict[str, Any]] = self._sample_arguments()
        numbers: list[int] = (
            [number]
            if number is not None
            else [n for n in QUERIES if n not in CHANGING_QUERIES]
        )
        for current in numbers:
            self._run(current, arguments.get(current, {}), options["sql"])

    def _sample_arguments(self) -> dict[int, dict[str, Any]]:
        """Sample values. Emails, slugs and words come from the database."""
        now = timezone.now()
        author: User | None = User.objects.filter(posts__isnull=False).first()
        post: Post | None = Post.objects.first()
        email: str = author.email if author else ""
        full_name_part: str = (
            f"{author.first_name} {author.last_name[:FULL_NAME_PART_LENGTH]}" if author else ""
        )
        word: str = post.title.split()[0] if post else ""

        return {
            4: {"slug": post.slug if post else ""},
            7: {"page": PAGE_NUMBER},
            8: {"word": word},
            9: {"domain": EMAIL_DOMAIN},
            11: {"slugs": [CATEGORY_SLUG, OTHER_CATEGORY_SLUG]},
            12: {"year": now.year, "month": now.month},
            13: {"days": LAST_DAYS},
            14: {"start": (now - timedelta(days=BETWEEN_DAYS)).date(), "end": now.date()},
            15: {"email": email.upper()},
            16: {"tag_slug": TAG_SLUG},
            17: {"category_slug": CATEGORY_SLUG},
            21: {"first_slug": TAG_SLUG, "second_slug": OTHER_TAG_SLUG},
            22: {"text": word},
            34: {"min_posts": MIN_TAG_POSTS},
            37: {"text": full_name_part},
            40: {"name": NEW_TAG_NAME},
            41: {"days": OLD_DRAFT_DAYS},
            42: {"category_slug": CATEGORY_SLUG, "tag_slug": TAG_SLUG},
            43: {"source_slug": SOURCE_CATEGORY_SLUG, "target_slug": TARGET_CATEGORY_SLUG},
        }

    def _run(self, number: int, arguments: dict[str, Any], show_sql: bool) -> None:
        function = QUERIES[number]
        annotations: list[str] = []

        with CaptureQueriesContext(connection) as context:
            result: Any = function(**arguments)
            if isinstance(result, QuerySet):
                annotations = list(result.query.annotations)
                result = list(result)  # the SQL runs here, inside "with"

        count: int = len(context.captured_queries)
        word: str = "query" if count == 1 else "queries"
        self.stdout.write(self.style.SUCCESS(f"#{number} {function.__name__} — {count} SQL {word}"))

        if show_sql:
            for query in context.captured_queries:
                self.stdout.write(query["sql"])

        self._print_result(result, annotations)

    def _print_result(self, result: Any, annotations: list[str]) -> None:
        if isinstance(result, list):
            for row in result[:ROWS_TO_SHOW]:
                self.stdout.write(f"  {self._format_row(row, annotations)}")
            self.stdout.write(f"  ({len(result)} rows)")
        elif isinstance(result, dict):
            for key, value in list(result.items())[:ROWS_TO_SHOW]:
                self.stdout.write(f"  {key}: {value}")
            self.stdout.write(f"  ({len(result)} keys)")
        else:
            self.stdout.write(f"  {result}")

    def _format_row(self, row: Any, annotations: list[str]) -> str:
        """A model object + the values added with annotate()."""
        if isinstance(row, Model) and annotations:
            values: dict[str, Any] = {name: getattr(row, name) for name in annotations}
            return f"{row} {values}"
        return str(row)
