import os
from .settings import *
# Isolated test database. Set TEAMBOARD_TEST_DB to a file for local smoke tests.
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": os.getenv("TEAMBOARD_TEST_DB", ":memory:")}}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
