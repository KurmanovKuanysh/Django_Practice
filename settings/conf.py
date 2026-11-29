from decouple import config


# ---------------------------------------
# Secrets and environment
#
SECRET_KEY = config("BLOG_SECRET_KEY", cast=str)
ENV_ID = config("BLOG_ENV_ID", cast=str)
ADMIN_URL = config("BLOG_ADMIN_URL", default="admin/", cast=str)

# ---------------------------------------
# Production database (used only in settings/env/prod.py)
#
DB_NAME = config("BLOG_DB_NAME", default="", cast=str)
DB_USER = config("BLOG_DB_USER", default="", cast=str)
DB_PASSWORD = config("BLOG_DB_PASSWORD", default="", cast=str)
DB_HOST = config("BLOG_DB_HOST", default="localhost", cast=str)
DB_PORT = config("BLOG_DB_PORT", default=5432, cast=int)
