from typing import Any

from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.request import Request as DRFRequest

from apps.blog.models import Post


class IsAuthorOrStaffCanDelete(BasePermission):
    message = "You don't have permission to change this post."

    def has_object_permission(
        self, request: DRFRequest, view: Any, obj: Post
    ) -> bool:
        if request.method in SAFE_METHODS:
            return True

        is_author: bool = obj.author_id == request.user.id
        if request.method == "DELETE":
            return is_author or request.user.is_staff
        return is_author
