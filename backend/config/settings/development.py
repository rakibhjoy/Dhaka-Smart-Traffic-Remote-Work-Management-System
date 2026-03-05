from .base import *

DEBUG = True
ALLOWED_HOSTS = ['*']

# SQLite for local development (no PostgreSQL required)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Disable Redis cache locally — use in-memory cache
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
    }
}

# Disable Channels Redis — use in-memory layer
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels.layers.InMemoryChannelLayer',
    }
}

# Remove django.contrib.gis (requires PostGIS) from dev
INSTALLED_APPS = [app for app in INSTALLED_APPS if app != 'django.contrib.gis']

EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
