from typing import Any

from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.request import Request as DRFRequest
from rest_framework.response import Response as DRFResponse
from rest_framework.status import HTTP_201_CREATED
from rest_framework.viewsets import ViewSet
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.abstracts.decorators import validate_serializer_data, with_current_user

from apps.abstracts.mixins import DRFResponseMixin
from apps.users.constants import ACCESS_TOKEN_HEADER, REFRESH_TOKEN_HEADER
from apps.users.serializers import (
    UserLoginSerializer,
    UserRegisterSerializer,
    UserSerializer,
    UserUpdateSerializer,
)


class UserViewSet(DRFResponseMixin, ViewSet):
    @action(
        methods=("POST",),
        detail=False,
        url_path="register",
        url_name="register",
        permission_classes=(AllowAny,),
    )
    @validate_serializer_data(serializer_class=UserRegisterSerializer)
    def register(
        self, request: DRFRequest, *args: Any, **kwargs: Any
    ) -> DRFResponse:
        user = kwargs["serializer"].save()
        return self.get_drf_response(
            request=request,
            data=user,
            serializer_class=UserRegisterSerializer,
            status_code=HTTP_201_CREATED,
        )

    @action(
        methods=("POST",),
        detail=False,
        url_path="login",
        url_name="login",
        permission_classes=(AllowAny,),
    )
    @validate_serializer_data(serializer_class=UserLoginSerializer)
    def login(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        user = kwargs["serializer"].validated_data["user"]
        refresh_token: RefreshToken = RefreshToken.for_user(user)
        return self.get_drf_response(
            request=request,
            data=user,
            serializer_class=UserSerializer,
            headers={
                ACCESS_TOKEN_HEADER: str(refresh_token.access_token),
                REFRESH_TOKEN_HEADER: str(refresh_token),
            },
        )

    @action(
        methods=("GET", "PATCH"),
        detail=False,
        url_path="me",
        url_name="me",
    )
    @with_current_user
    @validate_serializer_data(
        serializer_class=UserUpdateSerializer, methods=("PATCH",)
    )
    def me(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        if request.method == "PATCH":
            kwargs["serializer"].save()
        return self.get_drf_response(
            request=request, data=request.user, serializer_class=UserSerializer
        )


class HeaderTokenRefreshView(TokenRefreshView):
    def post(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        response: DRFResponse = super().post(request, *args, **kwargs)
        access_token: str = response.data.pop("access")
        response.data.pop("refresh", None)
        response[ACCESS_TOKEN_HEADER] = access_token
        return response
