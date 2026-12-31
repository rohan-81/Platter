import json

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoError
from django.core.mail import send_mail
from django.db import transaction
from django.middleware.csrf import get_token
from drf_spectacular.types import OpenApiTypes
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import (
    PermissionDenied,
    ValidationError,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken, TokenError

from .models import Account, Audit, Company


class LoginThrottle(AnonRateThrottle):
    scope = "login"


def require(ok, msg):
    if not ok:
        raise ValidationError(msg)


def allowed(user, key, verb="view", report=False):
    return user.role.administrator or verb in (
        user.role.reports if report else user.role.rights
    ).get(key, [])


def gate(*args):
    if not allowed(*args):
        raise PermissionDenied()


def log(user, obj, action, details=None):
    Audit.objects.create(
        company=obj.company,
        actor=user,
        action=action,
        resource=obj._meta.model_name,
        object_id=obj.pk,
        details=json.loads(json.dumps(details or {}, default=str)),
    )


def lock(company):
    return Company.objects.select_for_update().get(pk=company.pk)


def password(user, value):
    try:
        validate_password(value, user)
    except DjangoError as e:
        raise ValidationError(e.messages)
    user.set_password(value)
    user.epoch += 1
    user.save()


def cookies(u, refresh=None):
    if refresh is None:
        refresh = RefreshToken.for_user(u)
        refresh["epoch"] = u.epoch
    r = Response({"ok": True})
    for name, t in [("access", refresh.access_token), ("refresh", refresh)]:
        r.set_cookie(
            name,
            str(t),
            httponly=True,
            secure=not settings.LOCAL_DEV,
            samesite="Strict",
            path="/api/",
        )
    return r


class Session(APIView):
    serializer_class = OpenApiTypes.OBJECT

    def get_throttles(self):
        if self.request.method == "GET":
            return []
        return super().get_throttles()

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [LoginThrottle]

    def get(self, r):
        return Response(
            {"csrf": get_token(r), "session": bool(r.COOKIES.get("refresh"))}
        )

    @transaction.atomic
    def post(self, r):
        SessionAuthentication().enforce_csrf(r)
        d = r.data
        require(isinstance(d, dict), "Expected an object")
        op = d.get("action", "login")
        require(
            op in ("login", "refresh", "logout", "forgot", "reset"),
            "Unknown session action",
        )
        for key in ("handle", "password", "token", "code"):
            require(isinstance(d.get(key, ""), str), "Invalid credential format")
        if op == "reset":
            require(
                str(d.get("id", "")).isascii()
                and str(d.get("id", "")).isdigit()
                and len(str(d.get("id"))) < 19,
                "Invalid reset request",
            )
        if op in ["refresh", "logout"]:
            try:
                t = RefreshToken(r.COOKIES.get("refresh", ""))
                u = Account.objects.select_for_update().get(
                    pk=t["user_id"],
                    is_active=True,
                    company__active=True,
                    epoch=t["epoch"],
                )
                if op == "refresh":
                    return cookies(u, t)
                t.blacklist()
                u.epoch += 1
                u.save()
                log(u, u, "logout")
            except (TokenError, KeyError, Account.DoesNotExist):
                if op == "refresh":
                    return Response({"error": "Session expired"}, 401)
            response = Response({"ok": True})
            for name in ["access", "refresh"]:
                response.delete_cookie(name, path="/api/")
            return response
        if op == "reset":
            u = (
                Account.objects.select_for_update()
                .filter(pk=d.get("id"), is_active=True)
                .first()
            )
            require(
                u and default_token_generator.check_token(u, d.get("token")),
                "Reset link invalid or expired",
            )
            password(u, d.get("password", ""))
            log(u, u, "password reset")
            return Response({"ok": True})
        u = Account.objects.filter(
            company__code__iexact=d.get("code", ""),
            company__active=True,
            handle=d.get("handle", "").lower(),
            is_active=True,
        ).first()
        if op == "forgot":
            if u and u.email:
                url = f"{settings.APP_URL}/reset/{u.pk}/{default_token_generator.make_token(u)}"
                send_mail(
                    "Reset your Platter password",
                    url,
                    settings.DEFAULT_FROM_EMAIL,
                    [u.email],
                )
            return Response({"ok": True})
        if not u:
            Account().set_password("timing")
        if not u or not u.check_password(d.get("password", "")):
            return Response(
                {"error": "Check company code, username and password."}, 401
            )
        log(u, u, "login")
        return cookies(u)
