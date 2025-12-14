"""ASGI entrypoint wired for HTTP + WebSocket support via Django Channels."""

import os

from channels.auth import AuthMiddlewareStack
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator
from django.core.asgi import get_asgi_application
from django.core.exceptions import ImproperlyConfigured

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')

django_asgi_app = get_asgi_application()

try:
	from main.routing import websocket_urlpatterns
except Exception as exc:  # pragma: no cover - when app not ready yet
	raise ImproperlyConfigured('Failed loading websocket routing') from exc

application = ProtocolTypeRouter({
	'http': django_asgi_app,
	'websocket': AllowedHostsOriginValidator(
		AuthMiddlewareStack(URLRouter(websocket_urlpatterns))
	),
})
