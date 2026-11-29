from django.contrib import admin
from django.db.models import Count, QuerySet, TextField
from django.http import HttpRequest, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone

from unfold.admin import ModelAdmin, TabularInline
from unfold.contrib.filters.admin import (
    AutocompleteSelectFilter,
    ChoicesDropdownFilter,
    MultipleRelatedDropdownFilter,
    RangeDateTimeFilter,
    RelatedDropdownFilter,
)
from unfold.contrib.forms.widgets import WysiwygWidget
from unfold.decorators import action, display
from unfold.sections import TableSection

from apps.blog.models import Category, Comment, Post, Tag


COMMENT_PREVIEW_LENGTH = 60
COMMENTS_PER_PAGE = 10
SECTION_HEIGHT = 300


# ----------------------------------------------
# Category and Tag
#
class CategoryPostsSection(TableSection):
    """Click a category row: the posts of this category."""

    verbose_name = "Posts of the category"
    height = SECTION_HEIGHT
    related_name = "posts"
    fields = ["title", "status", "created_at"]


@admin.register(Category)
class CategoryAdmin(ModelAdmin):
    list_display = ("name", "slug", "posts_count")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}
    list_sections = [CategoryPostsSection]

    def get_queryset(self, request: HttpRequest) -> QuerySet[Category]:
        """Count posts with one query and load the posts for the section."""
        return (
            super()
            .get_queryset(request)
            .annotate(posts_total=Count("posts"))
            .prefetch_related("posts")
        )

    @display(description="Posts", ordering="posts_total")
    def posts_count(self, obj: Category) -> int:
        return obj.posts_total


@admin.register(Tag)
class TagAdmin(ModelAdmin):
    list_display = ("name", "slug", "posts_count")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}

    def get_queryset(self, request: HttpRequest) -> QuerySet[Tag]:
        return super().get_queryset(request).annotate(posts_total=Count("posts"))

    @display(description="Posts", ordering="posts_total")
    def posts_count(self, obj: Tag) -> int:
        return obj.posts_total


# ----------------------------------------------
# Comment
#
@admin.register(Comment)
class CommentAdmin(ModelAdmin):
    list_display = ("post_title", "author", "short_body", "created_at")
    list_filter = (
        ("post", AutocompleteSelectFilter),
        ("author", AutocompleteSelectFilter),
        ("created_at", RangeDateTimeFilter),
    )
    list_filter_submit = True
    search_fields = ("body", "author__email", "post__title")
    autocomplete_fields = ("post", "author")
    list_select_related = ("post", "author")

    @display(description="Post", ordering="post__title")
    def post_title(self, obj: Comment) -> str:
        return obj.post.title

    @display(description="Comment")
    def short_body(self, obj: Comment) -> str:
        if len(obj.body) <= COMMENT_PREVIEW_LENGTH:
            return obj.body
        return obj.body[:COMMENT_PREVIEW_LENGTH] + "..."


# ----------------------------------------------
# Post
#
class PostCommentsSection(TableSection):
    """Click a post row: the comments of this post."""

    verbose_name = "Comments"
    height = SECTION_HEIGHT
    related_name = "comments"
    fields = ["author", "body", "created_at"]


class CommentInline(TabularInline):
    """Comments on the post page, in their own tab, 10 per page."""

    model = Comment
    fields = ("author", "body", "created_at")
    readonly_fields = ("created_at",)
    autocomplete_fields = ("author",)
    extra = 0
    tab = True
    per_page = COMMENTS_PER_PAGE


@admin.register(Post)
class PostAdmin(ModelAdmin):
    # ---------- list page ----------
    list_display = (
        "display_header",
        "status_label",
        "category",
        "display_tags",
        "comments_count",
        "created_at",
    )
    list_filter = (
        ("status", ChoicesDropdownFilter),
        ("category", RelatedDropdownFilter),
        ("tags", MultipleRelatedDropdownFilter),
        ("author", AutocompleteSelectFilter),
        ("created_at", RangeDateTimeFilter),
    )
    list_filter_submit = True
    search_fields = ("title", "body", "author__email")
    list_sections = [PostCommentsSection]

    # ---------- actions ----------
    actions = ("publish_selected", "move_to_drafts")
    actions_row = ("toggle_status",)
    actions_list = ("publish_all_drafts",)
    actions_detail = ("open_comments",)
    actions_submit_line = ("save_and_publish",)

    # ---------- edit page ----------
    fieldsets = (
        ("Content", {"classes": ["tab"], "fields": ("title", "slug", "body")}),
        ("Classification", {"classes": ["tab"], "fields": ("category", "tags", "status")}),
        ("Meta", {"classes": ["tab"], "fields": ("author", "created_at", "updated_at")}),
    )
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ("author", "category", "tags")
    readonly_fields = ("created_at", "updated_at")
    formfield_overrides = {TextField: {"widget": WysiwygWidget}}
    warn_unsaved_form = True
    inlines = [CommentInline]

    def get_queryset(self, request: HttpRequest) -> QuerySet[Post]:
        """No N+1: JOIN for FK, one extra query for tags and comments."""
        return (
            super()
            .get_queryset(request)
            .select_related("author", "category")
            .prefetch_related("tags", "comments__author")
            # distinct=True: the tags filter adds a JOIN that repeats rows.
            .annotate(comments_total=Count("comments", distinct=True))
        )

    @display(description="Post", header=True)
    def display_header(self, obj: Post) -> list[str]:
        return [obj.title, obj.author.email]

    @display(description="Status", label={"published": "success", "draft": "warning"})
    def status_label(self, obj: Post) -> tuple[str, str]:
        return obj.status, obj.get_status_display()

    @display(description="Tags", dropdown=True)
    def display_tags(self, obj: Post) -> dict:
        tags: list[Tag] = obj.tags.all()  # uses prefetch, no new query
        return {
            "title": f"{len(tags)} tags",
            "items": [{"title": tag.name} for tag in tags],
        }

    @display(description="Comments", ordering="comments_total")
    def comments_count(self, obj: Post) -> int:
        return obj.comments_total

    # ---------- bulk actions (checkboxes) ----------
    @action(description="Publish selected")
    def publish_selected(self, request: HttpRequest, queryset: QuerySet[Post]) -> None:
        count: int = queryset.update(status=Post.Status.PUBLISHED, updated_at=timezone.now())
        self.message_user(request, f"{count} posts published.")

    @action(description="Move to drafts")
    def move_to_drafts(self, request: HttpRequest, queryset: QuerySet[Post]) -> None:
        count: int = queryset.update(status=Post.Status.DRAFT, updated_at=timezone.now())
        self.message_user(request, f"{count} posts moved to drafts.")

    # ---------- row action ----------
    @action(description="Publish / unpublish", url_path="toggle-status")
    def toggle_status(self, request: HttpRequest, object_id: int) -> HttpResponseRedirect:
        post: Post = get_object_or_404(Post, pk=object_id)
        post.status = (
            Post.Status.DRAFT
            if post.status == Post.Status.PUBLISHED
            else Post.Status.PUBLISHED
        )
        post.save(update_fields=["status", "updated_at"])
        self.message_user(request, f"«{post.title}» is now {post.get_status_display()}.")
        return redirect(reverse("admin:blog_post_changelist"))

    # ---------- action above the list ----------
    @action(description="Publish all drafts", url_path="publish-all-drafts")
    def publish_all_drafts(self, request: HttpRequest) -> HttpResponseRedirect:
        count: int = Post.objects.filter(status=Post.Status.DRAFT).update(
            status=Post.Status.PUBLISHED, updated_at=timezone.now()
        )
        self.message_user(request, f"{count} drafts published.")
        return redirect(reverse("admin:blog_post_changelist"))

    # ---------- action on the post page ----------
    @action(description="Open comments", url_path="open-comments")
    def open_comments(self, request: HttpRequest, object_id: int) -> HttpResponseRedirect:
        url: str = reverse("admin:blog_comment_changelist")
        return redirect(f"{url}?post__id__exact={object_id}")

    # ---------- next to the Save button ----------
    @action(description="Save & publish")
    def save_and_publish(self, request: HttpRequest, obj: Post) -> None:
        """Runs after the object is saved."""
        obj.status = Post.Status.PUBLISHED
        obj.save(update_fields=["status", "updated_at"])
        self.message_user(request, f"«{obj.title}» saved and published.")
