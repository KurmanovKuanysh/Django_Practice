from typing import Any

from django.db.models import Count, Q, QuerySet

from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticatedOrReadOnly
from rest_framework.request import Request as DRFRequest
from rest_framework.response import Response as DRFResponse
from rest_framework.status import HTTP_201_CREATED, HTTP_204_NO_CONTENT
from rest_framework.viewsets import ViewSet

from apps.abstracts.decorators import (
    find_queryset_object_by_query_pk,
    validate_serializer_data,
)
from apps.abstracts.mixins import DRFResponseMixin
from apps.blog.constants import CATEGORIES_CACHE_KEY, TAGS_CACHE_KEY
from apps.blog.mixins import CachedListMixin
from apps.blog.models import Category, Comment, Post, Tag
from apps.blog.paginators import PostPagination
from apps.blog.permissions import IsAuthorOrStaffCanDelete
from apps.blog.serializers import (
    CategorySerializer,
    CommentCreateSerializer,
    CommentSerializer,
    PostDetailSerializer,
    PostListSerializer,
    PostWriteSerializer,
    TagSerializer,
)
from apps.blog.tasks import send_new_comment_email


class CategoryViewSet(CachedListMixin, ViewSet):
    permission_classes = (AllowAny,)
    cache_key = CATEGORIES_CACHE_KEY
    queryset = Category.objects.order_by("name")
    serializer_class = CategorySerializer

class TagViewSet(CachedListMixin, ViewSet):
    permission_classes = (AllowAny,)
    cache_key = TAGS_CACHE_KEY
    queryset = Tag.objects.order_by("name")
    serializer_class = TagSerializer

def get_posts_with_details() -> QuerySet:
    return (
        Post.objects.select_related("author", "category")
        .prefetch_related("tags")
        .annotate(comments_count=Count("comments"))
    )


def get_visible_posts(request: DRFRequest) -> QuerySet:
    posts: QuerySet = get_posts_with_details()
    if request.user.is_authenticated:
        return posts.filter(
            Q(status=Post.Status.PUBLISHED) | Q(author=request.user)
        )
    return posts.filter(status=Post.Status.PUBLISHED)


def get_published_posts(request: DRFRequest) -> QuerySet:
    return Post.objects.filter(status=Post.Status.PUBLISHED)


class PostViewSet(DRFResponseMixin, ViewSet):
    permission_classes = (IsAuthenticatedOrReadOnly, IsAuthorOrStaffCanDelete)

    def list(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        posts: QuerySet = get_posts_with_details().filter(
            status=Post.Status.PUBLISHED
        )
        category_slug: str | None = request.query_params.get("category")
        if category_slug:
            posts = posts.filter(category__slug=category_slug)

        return self.get_drf_response(
            request=request,
            data=posts.order_by("-created_at", "-id"),
            serializer_class=PostListSerializer,
            paginator=PostPagination(),
        )

    @find_queryset_object_by_query_pk(queryset=get_visible_posts, entity_name="Post")
    def retrieve(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        return self.get_drf_response(
            request=request,
            data=kwargs["object"],
            serializer_class=PostDetailSerializer,
        )

    @validate_serializer_data(serializer_class=PostWriteSerializer)
    def create(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        post: Post = kwargs["serializer"].save(author=request.user)
        return self.get_drf_response(
            request=request,
            data=get_posts_with_details().get(pk=post.pk),
            serializer_class=PostDetailSerializer,
            status_code=HTTP_201_CREATED,
        )

    @find_queryset_object_by_query_pk(queryset=get_visible_posts, entity_name="Post")
    @validate_serializer_data(serializer_class=PostWriteSerializer)
    def partial_update(
        self, request: DRFRequest, *args: Any, **kwargs: Any
    ) -> DRFResponse:
        post: Post = kwargs["object"]
        self.check_object_permissions(request, post)
        kwargs["serializer"].save()
        return self.get_drf_response(
            request=request,
            data=get_posts_with_details().get(pk=post.pk),
            serializer_class=PostDetailSerializer,
        )

    @find_queryset_object_by_query_pk(queryset=get_visible_posts, entity_name="Post")
    def destroy(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        post: Post = kwargs["object"]
        self.check_object_permissions(request, post)
        post.delete()
        return DRFResponse(status=HTTP_204_NO_CONTENT)

    @action(
        methods=("GET", "POST"),
        detail=True,
        url_path="comments",
        url_name="comments",
    )
    @find_queryset_object_by_query_pk(queryset=get_published_posts, entity_name="Post")
    @validate_serializer_data(
        serializer_class=CommentCreateSerializer,
        methods=("POST",),
        with_instance=False,
    )
    def comments(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        post: Post = kwargs["object"]

        if request.method == "POST":
            comment: Comment = kwargs["serializer"].save(
                post=post, author=request.user
            )
            if post.author_id != request.user.id:
                send_new_comment_email.delay(comment.id)
            return self.get_drf_response(
                request=request,
                data=comment,
                serializer_class=CommentSerializer,
                status_code=HTTP_201_CREATED,
            )

        comments: QuerySet = (
            Comment.objects.filter(post=post)
            .select_related("author")
            .order_by("created_at", "id")
        )
        return self.get_drf_response(
            request=request,
            data=comments,
            serializer_class=CommentSerializer,
            many=True,
        )