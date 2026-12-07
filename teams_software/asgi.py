"""
ASGI config for teams_software project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.0/howto/deployment/asgi/
"""

import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from django.conf import settings
from django.contrib.staticfiles.handlers import ASGIStaticFilesHandler
import videocaller.routing

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'teams_software.settings')

# Get the default Django ASGI application
django_asgi_app = get_asgi_application()

# Wrap with static files handler if in DEBUG mode
if settings.DEBUG:
    django_asgi_app = ASGIStaticFilesHandler(django_asgi_app)

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": AuthMiddlewareStack(
        URLRouter(
            videocaller.routing.websocket_urlpatterns
        )
    ),
})