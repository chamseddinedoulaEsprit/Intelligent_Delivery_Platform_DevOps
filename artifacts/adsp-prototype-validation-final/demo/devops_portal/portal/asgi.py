"""ASGI entry point of the isolated demo: HTTP (Django) + read-only WebSocket push."""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'portal.demo_settings')
django_application = get_asgi_application()

from channels.auth import AuthMiddlewareStack  # noqa: E402  (needs Django set up first)
from channels.routing import ProtocolTypeRouter, URLRouter  # noqa: E402
from channels.security.websocket import AllowedHostsOriginValidator  # noqa: E402
from django.urls import path  # noqa: E402

from delivery.realtime import InvestigationConsumer, PipelineConsumer, UserConsumer  # noqa: E402

websocket_routes = [
    path('ws/live/', UserConsumer.as_asgi()),
    path('ws/pipelines/<uuid:pk>/', PipelineConsumer.as_asgi()),
    path('ws/investigations/<uuid:pk>/', InvestigationConsumer.as_asgi()),
]

application = ProtocolTypeRouter({
    'http': django_application,
    # Origin must match ALLOWED_HOSTS (blocks cross-site WebSocket hijacking); the Django session
    # authenticates the user; each consumer re-checks ownership.
    'websocket': AllowedHostsOriginValidator(AuthMiddlewareStack(URLRouter(websocket_routes))),
})
