from django.db.models import QuerySet
from functools import wraps

from rest_framework.request import Request as DRFRequest
from rest_framework.response import Response as DRFResponse
from typing import Callable, Any, Optional
from rest_framework.serializers import Serializer
from rest_framework.status import HTTP_400_BAD_REQUEST, HTTP_404_NOT_FOUND

BODY_METHODS = ['POST', 'PUT', 'PATCH']


def find_queryset_object_by_query_pk(
        queryset: QuerySet | Callable[[DRFRequest], QuerySet],
        entity_name: str,
) -> Callable:
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(
                self: Any, request: DRFRequest, *args: Any, **kwargs: Any
        ) -> DRFResponse:
            pk: str = kwargs.get("pk", "")
            if not pk.isdigit():
                return DRFResponse(
                    data={"detail": [f"{entity_name} ID must be a number."]},
                    status= HTTP_400_BAD_REQUEST
                )
            objects: QuerySet = (
                queryset(request) if callable(queryset) else queryset
            )
            try:
                kwargs["object"] = objects.get(pk=pk)
            except objects.model.DoesNotExist:
                return DRFResponse(
                    data={"detail": [f"{entity_name} with ID {pk} not found."]},
                    status= HTTP_404_NOT_FOUND,
                )
            return func(self, request, *args, **kwargs)
        return wrapper
    return decorator

def validate_serializer_data(
        serializer_class: type[Serializer],
        methods: Optional[tuple[str, ...]] = None,
        with_instance: bool = True,
) -> Callable:
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(
                self: Any, request: DRFRequest, *args: Any, **kwargs: Any
        ) -> DRFResponse:
            if methods is not None and request.method not in methods:
                return func(self, request, *args, **kwargs)
            data: Any = (
                request.data if request.method in BODY_METHODS else request.query_params
            )
            serializer: Serializer = serializer_class(
                instance=kwargs.get("object") if with_instance else None,
                data=data,
                partial=request.method == "PATCH",
                context={"request": request},
            )
            if not serializer.is_valid():
                return DRFResponse(
                    data=serializer.errors, status=HTTP_400_BAD_REQUEST
                )
            kwargs["serializer"] = serializer
            return func(self, request, *args, **kwargs)
        return wrapper
    return decorator

def with_current_user(func: Callable) -> Callable:
    @wraps(func)
    def wrapper(
            self: Any, request: DRFRequest, *args: Any, **kwargs: Any
    ) -> DRFResponse:
        kwargs["object"] = request.user
        return func(self, request, *args, **kwargs)
    return wrapper
