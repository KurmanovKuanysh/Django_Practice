from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.users.views import HeaderTokenRefreshView, UserViewSet


router = DefaultRouter(trailing_slash=False)
router.register(prefix="users", viewset=UserViewSet, basename="user")
urlpatterns = [
    path(
    "v1/token/refresh",
        HeaderTokenRefreshView.as_view(),
        name="token-refresh",
    ),
    path("v1/", include(router.urls)),
]
