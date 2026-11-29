import json
from typing import Any

from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from django.http import HttpRequest

from apps.blog.models import Category, Comment, Post
from settings.conf import ENV_ID


User = get_user_model()

PRODUCTION_ENV_ID = "prod"
TOP_AUTHORS_LIMIT = 5
PERCENT = 100


def environment_callback(request: HttpRequest) -> list[str]:
    """The badge next to the site name: Local (orange) or Production (red)."""
    if ENV_ID == PRODUCTION_ENV_ID:
        return ["Production", "danger"]
    return ["Local", "warning"]


def drafts_badge(request: HttpRequest) -> str | None:
    """The number of drafts next to "Posts" in the sidebar."""
    drafts: int = Post.objects.filter(status=Post.Status.DRAFT).count()
    return str(drafts) if drafts else None


def is_superuser(request: HttpRequest) -> bool:
    """The "Users & Access" menu is visible only to superusers."""
    return request.user.is_superuser


def dashboard_callback(request: HttpRequest, context: dict[str, Any]) -> dict[str, Any]:
    """Data for the admin home page (templates/admin/index.html)."""
    stats: dict[str, int] = Post.objects.aggregate(
        total=Count("id"),
        published=Count("id", filter=Q(status=Post.Status.PUBLISHED)),
        drafts=Count("id", filter=Q(status=Post.Status.DRAFT)),
    )
    total_posts: int = stats["total"]
    published_percent: int = round(stats["published"] * PERCENT / total_posts) if total_posts else 0

    categories = Category.objects.annotate(post_count=Count("posts")).order_by("name")
    chart_data: str = json.dumps(
        {
            "labels": [category.name for category in categories],
            "datasets": [
                {
                    "label": "Posts",
                    "data": [category.post_count for category in categories],
                },
            ],
        }
    )

    top_authors = (
        User.objects.annotate(post_count=Count("posts"))
        .order_by("-post_count", "email")[:TOP_AUTHORS_LIMIT]
    )

    context.update(
        {
            "cards": [
                {"title": "Users", "value": User.objects.count()},
                {"title": "Published posts", "value": stats["published"]},
                {"title": "Drafts", "value": stats["drafts"]},
                {"title": "Comments", "value": Comment.objects.count()},
            ],
            "chart_data": chart_data,
            "top_authors_table": {
                "headers": ["Author", "Email", "Posts"],
                "rows": [
                    [author.full_name, author.email, author.post_count]
                    for author in top_authors
                ],
            },
            "published_percent": published_percent,
            "drafts_percent": PERCENT - published_percent if total_posts else 0,
        }
    )
    return context
