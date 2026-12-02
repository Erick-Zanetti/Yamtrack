"""Auto-login middleware for single-user, private deployments.

When ``AUTO_LOGIN_USERNAME`` is set, every anonymous request is logged in as
that user, so the login page never shows up. Leave it empty (default) to keep
normal authentication.

Only enable this when the app is NOT reachable from the public internet
(e.g. Tailscale-only): anyone who can reach the port gets full access.
"""
from __future__ import annotations

import logging

from django.conf import settings
from django.contrib.auth import get_user_model, login

logger = logging.getLogger(__name__)

_BACKEND = "django.contrib.auth.backends.ModelBackend"


class AutoLoginMiddleware:
    """Log anonymous requests in as ``settings.AUTO_LOGIN_USERNAME``."""

    def __init__(self, get_response):
        """Store the next handler in the chain."""
        self.get_response = get_response

    def __call__(self, request):
        """Log the request in if auto-login is enabled and it is anonymous."""
        username = getattr(settings, "AUTO_LOGIN_USERNAME", "")
        if username and not request.user.is_authenticated:
            user = get_user_model().objects.filter(username=username).first()
            if user is None:
                logger.warning("AUTO_LOGIN_USERNAME=%s not found", username)
            elif user.is_active:
                login(request, user, backend=_BACKEND)
        return self.get_response(request)
