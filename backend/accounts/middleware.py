# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Demo mode: the sign-in data of the shared accounts cannot be changed (Q3299)."""

import json
import re
from collections.abc import Callable

from allauth.socialaccount.providers.base.constants import AuthProcess
from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse

SAFE_METHODS = ("GET", "HEAD", "OPTIONS")
# allauth's routes that change password, e-mail, phone, linked providers and
# authenticators: the headless API (browser and app clients), then the HTML pages.
ACCOUNT_CHANGES = re.compile(
    r"/_allauth/[^/]+/v1/account/"
    r"|/accounts/(password/change|password/set|email|2fa|3rdparty|social)/"
)
PROVIDER_TOKEN = re.compile(r"/_allauth/[^/]+/v1/auth/provider/token$")
# These routes sign in with a provider, or link it when `process` is "connect".
PROVIDER_REDIRECT = re.compile(
    r"/_allauth/[^/]+/v1/auth/provider/redirect$|/accounts/.+/login/"
)


def _asks_to_connect(request: HttpRequest) -> bool:
    """Whether the request starts linking a provider to the signed-in account.

    SocialAccountAdapter refuses the link itself; this answers before leaving the site."""
    if PROVIDER_TOKEN.match(request.path_info):
        try:
            data = json.loads(request.body)
        except ValueError:
            return False  # allauth answers 400
        return isinstance(data, dict) and data.get("process") == AuthProcess.CONNECT
    if PROVIDER_REDIRECT.match(request.path_info):
        sent = (request.POST.get("process"), request.GET.get("process"))
        return AuthProcess.CONNECT in sent
    return False


def _changes_sign_in(request: HttpRequest) -> bool:
    if request.method not in SAFE_METHODS and ACCOUNT_CHANGES.match(request.path_info):
        return True
    return _asks_to_connect(request)


class DemoAccountGuardMiddleware:
    """Answer 403 to every change of sign-in data while demo mode is on.

    The route decides, not the user: in demo mode every account is a demo account
    (accounts/demo.py), and allauth's app client is signed in by a header that only
    allauth reads, so `request.user` would be anonymous here."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if settings.BIOHACKIT_DEMO_MODE and _changes_sign_in(request):
            return JsonResponse(
                {"detail": "The demo accounts are shared and cannot be changed."},
                status=403,
            )
        return self.get_response(request)
