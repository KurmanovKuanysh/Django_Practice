from decouple import config
from datetime import timedelta

SECRET_KEY = config("BLOG_SECRET_KEY", cast=str)
ENV_ID = config("BLOG_ENV_ID", cast=str)
ADMIN_URL = config("BLOG_ADMIN_URL", default="admin/", cast=str)

DB_NAME = config("BLOG_DB_NAME", default="", cast=str)
DB_USER = config("BLOG_DB_USER", default="", cast=str)
DB_PASSWORD = config("BLOG_DB_PASSWORD", default="", cast=str)
DB_HOST = config("BLOG_DB_HOST", default="localhost", cast=str)
DB_PORT = config("BLOG_DB_PORT", default=5432, cast=int)

#redis
REDIS_URL = config("BLOG_REDIS_URL", cast=str)

#Djang rest framework
REST_FRAMEWORK = {
    "DEFAULT_PERMISSION_CLASSES":
        ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_AUTHENTICATION_CLASSES":
        ("rest_framework_simplejwt.authentication.JWTAuthentication",),
}

#Simple JWT
ACCESS_TOKEN_LIFETIME = timedelta(minutes=15)
REFRESH_TOKEN_LIFETIME = timedelta(days=1)

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": ACCESS_TOKEN_LIFETIME,
    "REFRESH_TOKEN_LIFETIME": REFRESH_TOKEN_LIFETIME,
    "SIGNING_KEY": SECRET_KEY,
    "AUTH_HEADER_TYPES": ("Bearer",),
}