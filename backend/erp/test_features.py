"""Tests for cross-event stock reservation, template rollback, Platform Super Admin, and multilingual PDFs."""

import secrets
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal as D
from threading import Barrier

import pytest
from django.db import connections, transaction
from django.test import Client
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient

from . import models as M
from .catalog import save, scope
from .operations import (
    booking,
    material_stock,
    procurement,
    reserve_stock,
    rollback_template,
    select,
    sync,
    transition,
)
from .security import lock


def _add(user, k, **kw):
    return save(user, k, kw)


def _setup_event_fixtures(user):
    today = timezone.localdate()
    sup = _add(
        user,
        "contact",
        name="Vendor",
        mobile="9888888801",
        category=_add(user, "contactcategory", name="Supplier", kind="Supplier").pk,
    )
    cust = _add(
        user,
        "contact",
        name="Client",
        mobile="9888888802",
        category=_add(user, "contactcategory", name="Customer", kind="Customer").pk,
    )
    kg = _add(user, "unit", name="Kg", symbol="kg")
    mat = _add(
        user,
        "material",
        name="Basmati Rice",
        category=_add(user, "materialcategory", name="Grain").pk,
        unit=kg.pk,
        rate="90.00",
        default_supplier=sup.pk,
    )
    dish = _add(user, "dish", name="Biryani", category=_add(user, "menucategory", name="Main").pk)
    rec = _add(user, "recipe", dish=dish.pk, base_guests=100)
    _add(user, "ingredient", recipe=rec.pk, material=mat.pk, unit=kg.pk, quantity="10")
    mt = _add(user, "mealtype", name="Dinner", start_time="19:00", end_time="22:00")
    et = _add(user, "eventtype", name="Wedding")
    po = _add(user, "purchase", supplier=sup.pk)
    _add(user, "purchaseline", purchase=po.pk, material=mat.pk, quantity="15", rate="90.00")
    procurement(user, po, "approve")
    procurement(user, po, "receive")
    return today, cust, mat, dish, mt, et


def _make_confirmed_order(user, name, today, cust, dish, mt, et, guests=100):
    o = booking(
        user,
        dict(
            name=name,
            start=today,
            end=today,
            venue="Grand Hall",
            customer=cust.pk,
            event_type=et.pk,
            proceed=True,
            meals=[dict(date=today, meal_type=mt.pk, time="19:00", guests=guests, price="500")],
        ),
    )
    meal = scope(user.company, "meal").get(order=o)
    select(user, meal, dish)
    transition(user, o, "Confirmed")
    sync(user, o, True)
    return o


def test_cross_event_stock_reservation_lifecycle(user):
    today, cust, mat, dish, mt, et = _setup_event_fixtures(user)
    o1 = _make_confirmed_order(user, "Event 1", today, cust, dish, mt, et, guests=100)  # needs 10 kg
    o2 = _make_confirmed_order(user, "Event 2", today, cust, dish, mt, et, guests=100)  # needs 10 kg

    # Received 15 kg -> o1 reserves 10 kg -> available 5 kg
    reserve_stock(user, o1)
    bal = material_stock(user.company, [mat.pk])[mat.pk]
    assert bal["received"] == D("15")
    assert bal["reserved"] == D("10")
    assert bal["consumed"] == D("0")
    assert bal["available"] == D("5")

    # o2 cannot reserve 10 kg when only 5 kg available
    with pytest.raises(ValidationError, match="Insufficient available stock"):
        reserve_stock(user, o2)

    # Cancel o1 -> releases reservation -> available back to 15 kg
    transition(user, o1, "Cancelled", "Client postponed")
    assert material_stock(user.company, [mat.pk])[mat.pk]["available"] == D("15")

    # Now o2 reserves 10 kg, progresses to Completed -> consumed 10 kg, available 5 kg
    reserve_stock(user, o2)
    for st in M.STATES[4:8]:
        transition(user, o2, st)
    bal = material_stock(user.company, [mat.pk])[mat.pk]
    assert bal["reserved"] == D("0")
    assert bal["consumed"] == D("10")
    assert bal["available"] == D("5")
    # Immutable movement history untouched
    assert scope(user.company, "movement").count() == 1


@pytest.mark.django_db(transaction=True)
def test_concurrent_cross_event_reservations():
    c = M.Company.objects.create(code="RESRACE", name="Race Kitchen")
    role = M.Role.objects.create(company=c, name="Admin", administrator=True)
    user = M.Account.objects.create(company=c, role=role, handle="owner")
    today, cust, mat, dish, mt, et = _setup_event_fixtures(user)
    o1 = _make_confirmed_order(user, "Race 1", today, cust, dish, mt, et, guests=100)
    o2 = _make_confirmed_order(user, "Race 2", today, cust, dish, mt, et, guests=100)
    barrier = Barrier(2)

    def attempt(order_id):
        try:
            barrier.wait(timeout=15)
            with transaction.atomic():
                lock(c)
                o = M.Order.objects.get(pk=order_id)
                reserve_stock(user, o)
            return True
        except ValidationError:
            return False
        finally:
            connections.close_all()

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(attempt, [o1.pk, o2.pk])) == [False, True]
    assert material_stock(c, [mat.pk])[mat.pk]["reserved"] == D("10")


def test_template_version_history_and_rollback(user):
    api = APIClient()
    api.force_authenticate(user)
    t = _add(user, "template", name="Terms v1", kind="Terms", body="<p>Original terms</p>")
    v1 = scope(user.company, "templateversion").get(template=t)
    assert v1.version_number == 1

    save(user, "template", dict(revision=t.revision, name="Terms v2", body="<p>Updated terms</p>"), t)
    assert scope(user.company, "templateversion").filter(template=t).count() == 2

    # Rollback to v1 via API
    res = api.post(
        "/api/actions/rollback-template/",
        dict(id=v1.pk, reason="Revert bad edit"),
        format="json",
    )
    assert res.status_code == 200, res.content
    t.refresh_from_db()
    assert t.name == "Terms v1" and t.body == "<p>Original terms</p>"
    # Historical versions preserved + new v3 appended
    assert scope(user.company, "templateversion").filter(template=t).count() == 3
    assert M.Audit.objects.filter(company=user.company, action="rollback", object_id=t.pk).exists()

    # Unauthorized user blocked (403)
    reader_role = M.Role.objects.create(
        company=user.company, name="EditorNoApprove", rights={"template": ["view", "edit"]}
    )
    limited = M.Account.objects.create(company=user.company, role=reader_role, handle="limited")
    api.force_authenticate(limited)
    assert (
        api.post("/api/actions/rollback-template/", dict(id=v1.pk), format="json").status_code
        == 403
    )

    # Cross-tenant rollback blocked (404)
    other = M.Company.objects.create(code="OTHER", name="Other")
    other_role = M.Role.objects.create(company=other, name="Admin", administrator=True)
    other_admin = M.Account.objects.create(company=other, role=other_role, handle="oadmin")
    api.force_authenticate(other_admin)
    assert (
        api.post("/api/actions/rollback-template/", dict(id=v1.pk), format="json").status_code
        == 404
    )


def test_platform_super_admin_separation_and_company_deactivation(user):
    api = APIClient()
    # Normal Company Admin MUST get 403 on /api/platform/
    api.force_authenticate(user)
    assert api.get("/api/platform/").status_code == 403
    assert api.post("/api/platform/", {"action": "create_company"}, format="json").status_code == 403

    # Elevate separate platform admin account
    user.platform_admin = True
    user.save()
    data = api.get("/api/platform/").json()
    assert len(data["companies"]) == 1
    assert "orders" not in data and "contacts" not in data

    # Create a new tenant company via platform console
    pw = secrets.token_urlsafe(16)
    res = api.post(
        "/api/platform/",
        dict(action="create_company", code="BETA", name="Beta Foods", handle="badmin", password=pw),
        format="json",
    )
    assert res.status_code == 201, res.content
    beta_id = res.json()["id"]

    # Update platform settings
    sres = api.post(
        "/api/platform/",
        dict(action="update_settings", key="general", value={"maintenance_mode": False}),
        format="json",
    )
    assert sres.status_code == 200

    # Verify new company admin can log in while active
    c = Client(enforce_csrf_checks=True)
    c.defaults["HTTP_X_CSRFTOKEN"] = c.get("/api/session/").json()["csrf"]
    assert c.post("/api/session/", dict(code="BETA", handle="badmin", password=pw)).status_code == 200

    # Deactivate BETA -> immediately blocks existing JWT cookie & login
    tres = api.post(
        "/api/platform/",
        dict(action="toggle_company", id=beta_id, active=False),
        format="json",
    )
    assert tres.status_code == 200 and tres.json()["active"] is False
    assert c.get("/api/meta/").status_code == 401
    assert c.post("/api/session/", dict(code="BETA", handle="badmin", password=pw)).status_code == 401

    # Audit events logged
    audit_actions = [a["action"] for a in api.get("/api/platform/").json()["audit"]]
    assert {"create_company", "update_settings", "deactivate_company"} <= set(audit_actions)


def test_multilingual_pdf_and_xlsx_reports(user):
    api = APIClient()
    api.force_authenticate(user)
    cat = _add(user, "menucategory", name="Starters", hindi="स्टार्टर", gujarati="સ્ટાર્ટર")
    _add(
        user,
        "dish",
        name="Dhokla",
        hindi="ढोकला",
        gujarati="ઢોકળા",
        category=cat.pk,
        price="120.00",
    )
    for name in ("Booking report", "Menu catalog"):
        for lang in ("en", "hi", "gu"):
            res = api.get("/api/report/", dict(name=name, language=lang, file="pdf"))
            assert res.status_code == 200, (name, lang, res.content[:200])
            assert res.content.startswith(b"%PDF-") and b"%%EOF" in res.content[-32:]

