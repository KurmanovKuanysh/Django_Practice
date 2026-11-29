from datetime import datetime, timedelta
from random import choice, randint, random, sample
from time import perf_counter
from typing import Any

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.utils import timezone
from django.utils.text import slugify
from faker import Faker

from apps.blog.models import Category, Comment, Post, Tag
from apps.blog.utils import build_unique_slug


User = get_user_model()

SEED_PASSWORD = "Seed-pass-2026"
EMAIL_DOMAIN = "example.com"

DEFAULT_USERS = 20
DEFAULT_POSTS = 100
DEFAULT_COMMENTS = 500

STAFF_SHARE = 0.1
MIN_STAFF_USERS = 1
INACTIVE_SHARE = 0.1
PUBLISHED_SHARE = 0.7
NO_CATEGORY_SHARE = 0.1
MAX_TAGS_PER_POST = 5
TITLE_MIN_WORDS = 3
TITLE_MAX_WORDS = 7
BODY_PARAGRAPHS = 3
COMMENT_MIN_SENTENCES = 1
COMMENT_MAX_SENTENCES = 3

DAYS_BACK = 365
SECONDS_IN_DAY = 60 * 60 * 24
EDITED_SHARE = 0.3
EDIT_MIN_DAYS = 1
EDIT_MAX_DAYS = 30

CATEGORY_NAMES = (
    "Python", "Django", "DevOps", "Databases",
    "Frontend", "Testing", "Career", "Security",
)
TAG_NAMES = (
    "ORM", "REST", "Redis", "Celery", "Docker", "SQL", "PostgreSQL", "Git",
    "Linux", "API", "Async", "Performance", "Tips", "Beginners", "Admin",
    "Caching", "Auth", "CI/CD", "Debugging", "Clean Code",
)


class Command(BaseCommand):
    help = "Fill the database with fake data."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--users", type=int, default=DEFAULT_USERS, help="Number of users to create")
        parser.add_argument("--posts", type=int, default=DEFAULT_POSTS, help="Number of posts to create")
        parser.add_argument("--comments", type=int, default=DEFAULT_COMMENTS, help="Number of comments to create")
        parser.add_argument("--clear", action="store_true", help="Delete existing data before seeding")

    def handle(self, *args: Any, **options: Any) -> None:
        start: float = perf_counter()
        users_count: int = options["users"]
        posts_count: int = options["posts"]
        comments_count: int = options["comments"]

        if min(users_count, posts_count, comments_count) < 0:
            raise CommandError("Numbers must not be negative.")

        if options["clear"]:
            self._clear()

        self.fake = Faker()
        self.now: datetime = timezone.now()

        created_users: int = self._create_users(users_count)
        authors: list = list(User.objects.all())
        if (posts_count or comments_count) and not authors:
            raise CommandError("There are no users. Create users first (--users).")

        categories, created_categories = self._create_named(Category, CATEGORY_NAMES)
        tags, created_tags = self._create_named(Tag, TAG_NAMES)
        posts: list[Post] = self._create_posts(posts_count, authors, categories, tags)
        created_comments: int = self._create_comments(comments_count, posts, authors)

        self.stdout.write(f"Users:      {created_users:>4} created")
        self.stdout.write(f"Categories: {created_categories:>4} created")
        self.stdout.write(f"Tags:       {created_tags:>4} created")
        self.stdout.write(f"Posts:      {len(posts):>4} created")
        self.stdout.write(f"Comments:   {created_comments:>4} created")
        self.stdout.write(self.style.SUCCESS(f"Done in {perf_counter() - start:.2f} seconds"))

    def _clear(self) -> None:
        """Delete everything except superusers (the order matters: PROTECT)."""
        Comment.objects.all().delete()
        Post.objects.all().delete()
        Tag.objects.all().delete()
        Category.objects.all().delete()
        User.objects.filter(is_superuser=False).delete()
        self.stdout.write(self.style.WARNING("Old data deleted."))

    def _create_users(self, count: int) -> int:
        """Unique emails from Faker names. The password is hashed once."""
        used_emails: set[str] = set(User.objects.values_list("email", flat=True))
        password_hash: str = make_password(SEED_PASSWORD)
        staff_count: int = max(MIN_STAFF_USERS, int(count * STAFF_SHARE)) if count else 0
        users: list = []

        for index in range(count):
            first_name: str = self.fake.first_name()
            last_name: str = self.fake.last_name()
            email: str = self._unique_email(first_name, last_name, used_emails)
            is_staff: bool = index < staff_count
            users.append(
                User(
                    email=email,
                    first_name=first_name,
                    last_name=last_name,
                    password=password_hash,
                    is_staff=is_staff,
                    is_active=is_staff or random() >= INACTIVE_SHARE,
                )
            )

        User.objects.bulk_create(users)
        return len(users)

    def _unique_email(self, first_name: str, last_name: str, used: set[str]) -> str:
        """emily.johnson@example.com, then emily.johnson2@example.com ..."""
        base: str = slugify(f"{first_name}.{last_name}").replace("-", ".")
        email: str = f"{base}@{EMAIL_DOMAIN}"
        number: int = 2
        while email in used:
            email = f"{base}{number}@{EMAIL_DOMAIN}"
            number += 1
        used.add(email)
        return email

    def _create_named(self, model: type, names: tuple[str, ...]) -> tuple[list, int]:
        """Categories or tags: skip the ones that exist."""
        existing: set[str] = set(model.objects.values_list("name", flat=True))
        new_objects: list = [
            model(name=name, slug=slugify(name)) for name in names if name not in existing
        ]
        model.objects.bulk_create(new_objects)
        return list(model.objects.filter(name__in=names)), len(new_objects)

    def _random_past_date(self) -> datetime:
        return self.now - timedelta(seconds=randint(0, DAYS_BACK * SECONDS_IN_DAY))

    def _create_posts(self, count: int, authors: list, categories: list, tags: list) -> list[Post]:
        taken_slugs: set[str] = set(Post.objects.values_list("slug", flat=True))
        posts: list[Post] = []

        for _ in range(count):
            title: str = self.fake.sentence(nb_words=randint(TITLE_MIN_WORDS, TITLE_MAX_WORDS)).rstrip(".")
            posts.append(
                Post(
                    title=title,
                    slug=build_unique_slug(title, taken_slugs),
                    body="\n\n".join(self.fake.paragraphs(nb=BODY_PARAGRAPHS)),
                    author=choice(authors),
                    category=None if random() < NO_CATEGORY_SHARE else choice(categories),
                    status=Post.Status.PUBLISHED if random() < PUBLISHED_SHARE else Post.Status.DRAFT,
                )
            )

        posts = Post.objects.bulk_create(posts)

        # HW3: auto_now / auto_now_add overwrite dates in bulk_create,
        # so we set them after it and save with one bulk_update.
        for post in posts:
            post.created_at = self._random_past_date()
            if random() < EDITED_SHARE:
                edited_at: datetime = post.created_at + timedelta(days=randint(EDIT_MIN_DAYS, EDIT_MAX_DAYS))
                post.updated_at = min(edited_at, self.now)
            else:
                post.updated_at = post.created_at
            post.tags.set(sample(tags, randint(0, min(MAX_TAGS_PER_POST, len(tags)))))

        Post.objects.bulk_update(posts, ["created_at", "updated_at"])
        return posts

    def _create_comments(self, count: int, new_posts: list[Post], authors: list) -> int:
        if not count:
            return 0

        published: list[Post] = [p for p in new_posts if p.status == Post.Status.PUBLISHED]
        if not published:
            published = list(Post.objects.filter(status=Post.Status.PUBLISHED).only("id", "created_at"))
        if not published:
            raise CommandError("There are no published posts. Create posts first (--posts).")

        comments: list[Comment] = [
            Comment(
                post=choice(published),
                author=choice(authors),
                body=" ".join(self.fake.sentences(nb=randint(COMMENT_MIN_SENTENCES, COMMENT_MAX_SENTENCES))),
            )
            for _ in range(count)
        ]
        comments = Comment.objects.bulk_create(comments)

        for comment in comments:
            post_created_at: datetime = comment.post.created_at
            comment.created_at = post_created_at + (self.now - post_created_at) * random()

        Comment.objects.bulk_update(comments, ["created_at"])
        return len(comments)
