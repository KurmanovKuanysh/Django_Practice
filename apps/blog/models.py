from django.conf import settings
from django.db.models import (
    CASCADE,
    PROTECT,
    SET_NULL,
    CharField,
    DateTimeField,
    ForeignKey,
    Index,
    ManyToManyField,
    Model,
    SlugField,
    TextChoices,
    TextField,
)


class Category(Model):
    """A category of posts: Python, Django, DevOps ..."""

    NAME_MAX_LEN = 100

    name = CharField(max_length=NAME_MAX_LEN, unique=True)
    slug = SlugField(max_length=NAME_MAX_LEN, unique=True)

    class Meta:
        ordering = ("name",)
        verbose_name = "category"
        verbose_name_plural = "categories"

    def __str__(self) -> str:
        return self.name


class Tag(Model):
    """A tag of posts: ORM, REST, Redis ..."""

    NAME_MAX_LEN = 50

    name = CharField(max_length=NAME_MAX_LEN, unique=True)
    slug = SlugField(max_length=NAME_MAX_LEN, unique=True)

    class Meta:
        ordering = ("name",)
        verbose_name = "tag"
        verbose_name_plural = "tags"

    def __str__(self) -> str:
        return self.name


class Post(Model):
    """A blog post."""

    TITLE_MAX_LEN = 200
    SLUG_MAX_LEN = 255
    STATUS_MAX_LEN = 10

    class Status(TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"

    title = CharField(max_length=TITLE_MAX_LEN)
    slug = SlugField(max_length=SLUG_MAX_LEN, unique=True)
    body = TextField()
    author = ForeignKey(
        to=settings.AUTH_USER_MODEL,
        on_delete=PROTECT,
        related_name="posts",
    )
    category = ForeignKey(
        to=Category,
        on_delete=SET_NULL,
        null=True,
        blank=True,
        related_name="posts",
    )
    tags = ManyToManyField(to=Tag, blank=True, related_name="posts")
    status = CharField(max_length=STATUS_MAX_LEN, choices=Status, default=Status.DRAFT)
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "post"
        verbose_name_plural = "posts"
        indexes = [
            Index(fields=("status", "-created_at"), name="post_status_created_idx"),
        ]

    def __str__(self) -> str:
        return self.title


class Comment(Model):
    """A comment under a post."""

    post = ForeignKey(to=Post, on_delete=CASCADE, related_name="comments")
    author = ForeignKey(
        to=settings.AUTH_USER_MODEL,
        on_delete=PROTECT,
        related_name="comments",
    )
    body = TextField()
    created_at = DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "comment"
        verbose_name_plural = "comments"

    def __str__(self) -> str:
        return f"Comment #{self.id} on post #{self.post_id}"
