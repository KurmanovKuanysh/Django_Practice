from typing import Any

from django.core.cache import cache
from django.db.models import QuerySet

from rest_framework.request import Request as DRFRequest
from rest_framework.response import Response as DRFResponse
from rest_framework.serializers import Serializer
from rest_framework.status import HTTP_200_OK

from apps.blog.constants import LIST_CACHE_TIMEOUT


class CachedListMixin:
    cache_key: str
    queryset: QuerySet
    serializer_class: type[Serializer]

    def list(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        data = cache.get(self.cache_key)
        if data is None:
            data = self.serializer_class(self.queryset.all(), many=True).data
            cache.set(self.cache_key, data, LIST_CACHE_TIMEOUT)
        return DRFResponse(data=data, status=HTTP_200_OK)
