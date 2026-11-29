from django.contrib import admin
from django.urls import include, path

from settings.conf import ADMIN_URL


urlpatterns = [
    path(ADMIN_URL, admin.site.urls),
    path("api/auths/", include("apps.users.urls")),
    path("api/blog/", include("apps.blog.urls")),
]
