"""50 ORM queries of Homework 3. One function for each query."""
from datetime import date, timedelta
from typing import Any, Callable

from django.contrib.auth import get_user_model
from django.db.models import (
    Avg,
    Case,
    Count,
    Exists,
    F,
    Max,
    Min,
    OuterRef,
    Prefetch,
    Q,
    QuerySet,
    Subquery,
    Value,
    When,
)
from django.db.models.functions import Coalesce, Concat, TruncMonth
from django.utils import timezone
from django.utils.text import slugify

from apps.blog.models import Category, Comment, Post, Tag


User = get_user_model()

NEWEST_POSTS_LIMIT = 5
PAGE_SIZE = 10
EDIT_THRESHOLD = timedelta(hours=1)
UNCATEGORIZED = "Uncategorized"
TOP_AUTHORS_LIMIT = 5
AVERAGE_DIGITS = 2
HOT_COMMENTS = 10
NORMAL_COMMENTS = 3
POPULARITY_HOT = "hot"
POPULARITY_NORMAL = "normal"
POPULARITY_QUIET = "quiet"
FEED_LIMIT = 50
NEWEST_WITH_TAGS_LIMIT = 20


# ----------------------------------------------
# Level 1 — First queries
#
def categories_by_name() -> QuerySet[Category]:
    """#1 All categories, A → Z."""
    return Category.objects.order_by("name")


def published_posts() -> QuerySet[Post]:
    """#2 Published posts, newest first."""
    return Post.objects.filter(status=Post.Status.PUBLISHED).order_by("-created_at")


def newest_published_posts() -> QuerySet[Post]:
    """#3 The 5 newest published posts."""
    return published_posts()[:NEWEST_POSTS_LIMIT]


def post_by_slug(slug: str) -> Post | None:
    """#4 The post with this slug or None."""
    return Post.objects.filter(slug=slug).first()


def active_users_count() -> int:
    """#5 Active users without staff."""
    return User.objects.filter(is_active=True, is_staff=False).count()


def has_drafts() -> bool:
    """#6 Is there at least one draft?"""
    return Post.objects.filter(status=Post.Status.DRAFT).exists()


def published_posts_page(page: int) -> QuerySet[Post]:
    """#7 One page of published posts, 10 per page."""
    offset: int = (page - 1) * PAGE_SIZE
    return published_posts()[offset:offset + PAGE_SIZE]


# ----------------------------------------------
# Level 2 — Field lookups
#
def posts_with_word_in_title(word: str) -> QuerySet[Post]:
    """#8 Title contains the word, any letter case."""
    return Post.objects.filter(title__icontains=word)


def users_with_email_domain(domain: str) -> QuerySet[User]:
    """#9 Email ends with @domain."""
    return User.objects.filter(email__iendswith=f"@{domain}")


def posts_without_category() -> QuerySet[Post]:
    """#10 Posts without a category."""
    return Post.objects.filter(category__isnull=True)


def categories_by_slugs(slugs: list[str]) -> QuerySet[Category]:
    """#11 Categories whose slug is in the list."""
    return Category.objects.filter(slug__in=slugs)


def posts_in_month(year: int, month: int) -> QuerySet[Post]:
    """#12 Posts created in this month."""
    return Post.objects.filter(created_at__year=year, created_at__month=month)


def posts_last_days(days: int) -> QuerySet[Post]:
    """#13 Posts of the last `days` days."""
    return Post.objects.filter(created_at__gte=timezone.now() - timedelta(days=days))


def posts_between(start: date, end: date) -> QuerySet[Post]:
    """#14 Posts from `start` to `end`, both days included."""
    return Post.objects.filter(created_at__date__range=(start, end))


# ----------------------------------------------
# Level 3 — Queries across relations
#
def author_published_posts(email: str) -> QuerySet[Post]:
    """#15 Published posts of the author with this email."""
    return Post.objects.filter(status=Post.Status.PUBLISHED, author__email__iexact=email)


def posts_with_tag(tag_slug: str) -> QuerySet[Post]:
    """#16 Posts with this tag."""
    return Post.objects.filter(tags__slug=tag_slug)


def comments_in_category(category_slug: str) -> QuerySet[Comment]:
    """#17 Comments on posts of this category."""
    return Comment.objects.filter(post__category__slug=category_slug)


def users_with_published_posts() -> QuerySet[User]:
    """#18 Users with at least one published post, each once."""
    return User.objects.filter(posts__status=Post.Status.PUBLISHED).distinct()


def posts_without_tags() -> QuerySet[Post]:
    """#19 Posts without tags."""
    return Post.objects.filter(tags__isnull=True)


def users_without_comments() -> QuerySet[User]:
    """#20 Users who never wrote a comment."""
    return User.objects.filter(comments__isnull=True)


def posts_with_both_tags(first_slug: str, second_slug: str) -> QuerySet[Post]:
    """#21 Posts with BOTH tags: two filter() calls = two JOINs."""
    return Post.objects.filter(tags__slug=first_slug).filter(tags__slug=second_slug)


# ----------------------------------------------
# Level 4 — Q and F
#
def search_posts(text: str) -> QuerySet[Post]:
    """#22 Text in the title or in the body."""
    return Post.objects.filter(Q(title__icontains=text) | Q(body__icontains=text))


def published_posts_missing_info() -> QuerySet[Post]:
    """#23 Published posts without a category or without tags."""
    return (
        Post.objects.filter(status=Post.Status.PUBLISHED)
        .filter(Q(category__isnull=True) | Q(tags__isnull=True))
        .distinct()
    )


def edited_posts() -> QuerySet[Post]:
    """#24 Edited more than 1 hour after creation."""
    return Post.objects.filter(updated_at__gt=F("created_at") + EDIT_THRESHOLD)


def comments_by_post_author() -> QuerySet[Comment]:
    """#25 Comments of the post author under their own post."""
    return Comment.objects.filter(author=F("post__author"))


def comments_before_post() -> QuerySet[Comment]:
    """#26 Comments created before their post (must be empty)."""
    return Comment.objects.filter(created_at__lt=F("post__created_at"))


# ----------------------------------------------
# Level 5 — values and values_list
#
def published_authors_emails() -> list[str]:
    """#27 Unique emails of authors with published posts, A → Z."""
    return list(
        Post.objects.filter(status=Post.Status.PUBLISHED)
        .order_by("author__email")
        .values_list("author__email", flat=True)
        .distinct()
    )


def published_posts_overview() -> list[dict[str, Any]]:
    """#28 title, author_email, category_name of published posts."""
    return list(
        Post.objects.filter(status=Post.Status.PUBLISHED).values(
            "title",
            author_email=F("author__email"),
            category_name=Coalesce(F("category__name"), Value(UNCATEGORIZED)),
        )
    )


# ----------------------------------------------
# Level 6 — aggregate
#
def posts_stats() -> dict[str, Any]:
    """#29 Totals and dates in one SQL query."""
    return Post.objects.aggregate(
        total=Count("id"),
        published=Count("id", filter=Q(status=Post.Status.PUBLISHED)),
        drafts=Count("id", filter=Q(status=Post.Status.DRAFT)),
        first_post_at=Min("created_at"),
        last_post_at=Max("created_at"),
    )


def average_comments_per_post() -> float:
    """#30 Average number of comments on a published post."""
    result: dict[str, Any] = (
        Post.objects.filter(status=Post.Status.PUBLISHED)
        .annotate(comment_count=Count("comments"))
        .aggregate(average=Avg("comment_count", default=0.0))
    )
    return round(float(result["average"]), AVERAGE_DIGITS)


# ----------------------------------------------
# Level 7 — annotate
#
def categories_with_post_count() -> QuerySet[Category]:
    """#31 Categories with post_count, most posts first."""
    return Category.objects.annotate(post_count=Count("posts")).order_by("-post_count", "name")


def categories_with_published_count() -> QuerySet[Category]:
    """#32 Categories with published_count, also with 0."""
    return Category.objects.annotate(
        published_count=Count("posts", filter=Q(posts__status=Post.Status.PUBLISHED))
    )


def top_authors() -> QuerySet[User]:
    """#33 Top 5 users by published posts."""
    return User.objects.annotate(
        published_count=Count("posts", filter=Q(posts__status=Post.Status.PUBLISHED))
    ).order_by("-published_count", "email")[:TOP_AUTHORS_LIMIT]


def popular_tags(min_posts: int) -> QuerySet[Tag]:
    """#34 Tags used in at least `min_posts` posts."""
    return Tag.objects.annotate(post_count=Count("posts")).filter(post_count__gte=min_posts)


def posts_per_status() -> list[dict[str, Any]]:
    """#35 Number of posts for each status."""
    return list(Post.objects.values("status").annotate(count=Count("id")).order_by("status"))


def users_activity() -> QuerySet[User]:
    """#36 post_count and comment_count. distinct=True: no multiplying."""
    return User.objects.annotate(
        post_count=Count("posts", distinct=True),
        comment_count=Count("comments", distinct=True),
    )


# ----------------------------------------------
# Level 8 — Database functions and conditions
#
def search_users_by_full_name(text: str) -> QuerySet[User]:
    """#37 Build "First Last" in the database, then filter by it."""
    return User.objects.annotate(
        full_name_db=Concat("first_name", Value(" "), "last_name")
    ).filter(full_name_db__icontains=text)


def published_posts_per_month() -> list[dict[str, Any]]:
    """#38 Published posts per month, oldest first."""
    return list(
        Post.objects.filter(status=Post.Status.PUBLISHED)
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(count=Count("id"))
        .order_by("month")
    )


def posts_with_popularity() -> QuerySet[Post]:
    """#39 comment_count and popularity: hot / normal / quiet."""
    return Post.objects.annotate(comment_count=Count("comments")).annotate(
        popularity=Case(
            When(comment_count__gte=HOT_COMMENTS, then=Value(POPULARITY_HOT)),
            When(comment_count__gte=NORMAL_COMMENTS, then=Value(POPULARITY_NORMAL)),
            default=Value(POPULARITY_QUIET),
        )
    )


# ----------------------------------------------
# Level 9 — Changing data (run only with --number)
#
def get_or_create_tag(name: str) -> tuple[Tag, bool]:
    """#40 Search by slug: "Django ORM" and "django orm" are the same tag."""
    return Tag.objects.get_or_create(slug=slugify(name), defaults={"name": name})


def publish_old_drafts(days: int) -> int:
    """#41 Drafts older than `days` → published, one UPDATE."""
    now = timezone.now()
    return Post.objects.filter(
        status=Post.Status.DRAFT,
        created_at__lt=now - timedelta(days=days),
    ).update(status=Post.Status.PUBLISHED, updated_at=now)


def tag_category_posts(category_slug: str, tag_slug: str) -> int:
    """#42 Add the tag to every post of the category (no duplicates)."""
    tag: Tag = Tag.objects.get(slug=tag_slug)
    post_ids: list[int] = list(
        Post.objects.filter(category__slug=category_slug).values_list("id", flat=True)
    )
    tag.posts.add(*post_ids)  # add() skips posts that already have the tag
    return len(post_ids)


def merge_categories(source_slug: str, target_slug: str) -> int:
    """#43 Move posts first, then delete the source (SET_NULL!)."""
    target: Category = Category.objects.get(slug=target_slug)
    moved: int = Post.objects.filter(category__slug=source_slug).update(category=target)
    Category.objects.filter(slug=source_slug).delete()
    return moved


def delete_inactive_users_comments() -> int:
    """#44 Delete comments of inactive users."""
    deleted, _ = Comment.objects.filter(author__is_active=False).delete()
    return deleted


# ----------------------------------------------
# Level 10 — select_related and prefetch_related
#
def published_feed() -> list[str]:
    """#45 "title | email | category", exactly 1 SQL query."""
    posts = published_posts().select_related("author", "category")[:FEED_LIMIT]
    return [
        f"{post.title} | {post.author.email} | "
        f"{post.category.name if post.category else UNCATEGORIZED}"
        for post in posts
    ]


def newest_posts_with_tags() -> list[str]:
    """#46 "title: tag1, tag2", at most 2 SQL queries."""
    posts = Post.objects.order_by("-created_at").prefetch_related("tags")[:NEWEST_WITH_TAGS_LIMIT]
    return [f"{post.title}: {', '.join(tag.name for tag in post.tags.all())}" for post in posts]


def categories_with_published_posts() -> dict[str, list[str]]:
    """#47 {category: [published titles, newest first]}, at most 2 queries."""
    categories = Category.objects.prefetch_related(
        Prefetch(
            "posts",
            queryset=Post.objects.filter(status=Post.Status.PUBLISHED).order_by("-created_at"),
            to_attr="published_posts",
        )
    )
    return {
        category.name: [post.title for post in category.published_posts]
        for category in categories
    }


# ----------------------------------------------
# Level 11 — Subquery and Exists
#
def posts_with_last_comment() -> QuerySet[Post]:
    """#48 Published posts with the body of the newest comment."""
    newest_comment = (
        Comment.objects.filter(post=OuterRef("pk")).order_by("-created_at").values("body")[:1]
    )
    return Post.objects.filter(status=Post.Status.PUBLISHED).annotate(
        last_comment=Subquery(newest_comment)
    )


def posts_with_staff_comments() -> QuerySet[Post]:
    """#49 Posts with a comment from a staff user (Exists)."""
    staff_comments = Comment.objects.filter(post=OuterRef("pk"), author__is_staff=True)
    return Post.objects.filter(Exists(staff_comments))


def users_with_draft_as_latest_post() -> QuerySet[User]:
    """#50 Users whose newest post is a draft."""
    latest_status = (
        Post.objects.filter(author=OuterRef("pk")).order_by("-created_at").values("status")[:1]
    )
    return User.objects.annotate(latest_post_status=Subquery(latest_status)).filter(
        latest_post_status=Post.Status.DRAFT
    )


QUERIES: dict[int, Callable[..., Any]] = {
    1: categories_by_name,
    2: published_posts,
    3: newest_published_posts,
    4: post_by_slug,
    5: active_users_count,
    6: has_drafts,
    7: published_posts_page,
    8: posts_with_word_in_title,
    9: users_with_email_domain,
    10: posts_without_category,
    11: categories_by_slugs,
    12: posts_in_month,
    13: posts_last_days,
    14: posts_between,
    15: author_published_posts,
    16: posts_with_tag,
    17: comments_in_category,
    18: users_with_published_posts,
    19: posts_without_tags,
    20: users_without_comments,
    21: posts_with_both_tags,
    22: search_posts,
    23: published_posts_missing_info,
    24: edited_posts,
    25: comments_by_post_author,
    26: comments_before_post,
    27: published_authors_emails,
    28: published_posts_overview,
    29: posts_stats,
    30: average_comments_per_post,
    31: categories_with_post_count,
    32: categories_with_published_count,
    33: top_authors,
    34: popular_tags,
    35: posts_per_status,
    36: users_activity,
    37: search_users_by_full_name,
    38: published_posts_per_month,
    39: posts_with_popularity,
    40: get_or_create_tag,
    41: publish_old_drafts,
    42: tag_category_posts,
    43: merge_categories,
    44: delete_inactive_users_comments,
    45: published_feed,
    46: newest_posts_with_tags,
    47: categories_with_published_posts,
    48: posts_with_last_comment,
    49: posts_with_staff_comments,
    50: users_with_draft_as_latest_post,
}
