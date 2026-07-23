import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

if (BASE_DIR.parent / 'infra' / 'dev' / '.env').exists():
    load_dotenv(BASE_DIR.parent / 'infra' / 'dev' / '.env')


def get_required_env(name, default=None):
    param = os.getenv(name, default)
    if param is None:
        raise AttributeError(f'Missing environment variable {name}')
    return param


MODE = get_required_env('MODE', 'dev')
DEV_MODE = MODE == 'dev'

SECRET_KEY = get_required_env('DJANGO_SECRET_KEY', 'dev-only-insecure-key' if DEV_MODE else None)
DEBUG = get_required_env('DEBUG', 'False').lower() == 'true'
ALLOWED_HOSTS = get_required_env('ALLOWED_HOSTS', '127.0.0.1,localhost').split(',')

INSTALLED_APPS = [
    'jazzmin',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'corsheaders',
    'rest_framework',
    'drf_spectacular',

    'users',
    'polls',
]

AUTH_USER_MODEL = 'users.User'

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

FRONTEND_ORIGINS = [origin.strip() for origin in os.getenv('FRONTEND_ORIGINS', '').split(',') if origin.strip()]
LOCALHOST_FRONTEND_ORIGINS = [
    'http://localhost:5173',
    'http://localhost:3000',
    'http://127.0.0.1:5173',
    'http://127.0.0.1:3000',
]
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOWED_ORIGINS = list({*FRONTEND_ORIGINS, *LOCALHOST_FRONTEND_ORIGINS})
CORS_ALLOW_CREDENTIALS = True

CSRF_TRUSTED_ORIGINS = [
    *LOCALHOST_FRONTEND_ORIGINS,
    *FRONTEND_ORIGINS,
    'http://127.0.0.1:8080',
    'http://localhost:8080',
]
HOST = os.getenv('HOST', '')
if HOST:
    _nginx_port = os.getenv('NGINX_PORT_APP', '8080')
    CSRF_TRUSTED_ORIGINS += [f'http://{HOST}', f'http://{HOST}:{_nginx_port}', f'https://{HOST}']

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
X_FRAME_OPTIONS = 'SAMEORIGIN'
SESSION_COOKIE_HTTPONLY = True
if not DEV_MODE:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True

ROOT_URLCONF = 'voting.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'voting.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': get_required_env('POSTGRES_DB'),
        'USER': get_required_env('POSTGRES_USER'),
        'PASSWORD': get_required_env('POSTGRES_PASSWORD'),
        'HOST': get_required_env('POSTGRES_HOST', 'localhost'),
        'PORT': get_required_env('POSTGRES_PORT', '5432'),
        'CONN_HEALTH_CHECKS': True,
        'CONN_MAX_AGE': 600,
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'ru'
TIME_ZONE = get_required_env('TZ', 'Europe/Moscow')
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

REST_FRAMEWORK = {
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_THROTTLE_RATES': {'vote': '30/min'},
    'NUM_PROXIES': 1,
}
if not DEV_MODE:
    REST_FRAMEWORK['DEFAULT_RENDERER_CLASSES'] = ('rest_framework.renderers.JSONRenderer',)

SPECTACULAR_SETTINGS = {
    'TITLE': 'Voting API',
    'DESCRIPTION': 'Сервис голосований: анонимные пользователи голосуют за персонажей',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
}

REDIS_HOST = get_required_env('REDIS_HOST', 'localhost')
REDIS_PORT = get_required_env('REDIS_PORT', '6379')
REDIS_PASSWORD = os.getenv('REDIS_PASSWORD', '')
_redis_auth = f':{REDIS_PASSWORD}@' if REDIS_PASSWORD else ''
REDIS_URL = f'redis://{_redis_auth}{REDIS_HOST}:{REDIS_PORT}'

CELERY_BROKER_URL = f'{REDIS_URL}/0'
CELERY_TASK_IGNORE_RESULT = True
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': f'{REDIS_URL}/1',
    }
}
SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
SESSION_CACHE_ALIAS = 'default'

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'console': {
            'format': '%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'console',
        },
    },
    'loggers': {
        '': {
            'level': os.getenv('LOG_LEVEL', 'INFO'),
            'handlers': ['console'],
        },
        'django.request': {
            'level': 'WARNING',
            'handlers': ['console'],
            'propagate': False,
        },
    },
}

JAZZMIN_SETTINGS = {
    'site_title': 'Голосование',
    'site_header': 'Голосование',
    'site_brand': 'Голосование',
    'welcome_sign': 'Админка сервиса голосований',
    'related_modal_active': True,
}

EMAIL_HOST = os.getenv('EMAIL_HOST', '')
if EMAIL_HOST:
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_PORT = int(os.getenv('EMAIL_PORT', '587'))
    EMAIL_HOST_USER = os.getenv('SMTP_USER', '')
    EMAIL_HOST_PASSWORD = os.getenv('SMTP_PASSWORD', '')
    EMAIL_USE_TLS = os.getenv('EMAIL_USE_TLS', 'True').lower() == 'true'
else:
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
DEFAULT_FROM_EMAIL = os.getenv('SMTP_FROM', 'voting@example.com')
