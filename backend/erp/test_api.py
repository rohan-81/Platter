import io
import secrets

import pytest
from django.core.cache import cache
from django.test import Client
from django.utils import timezone
from openpyxl import load_workbook

from . import models as M
from .catalog import save


@pytest.fixture
def api(user):
    cache.clear()
    client = Client(enforce_csrf_checks=True)
    key = secrets.token_urlsafe(24)
    user.set_password(key)
    user.save()
    url = "/api/session/"
    creds = dict(code="TEST", handle="owner", password=key)
    assert client.post(url, creds).status_code == 403
    client.defaults["HTTP_X_CSRFTOKEN"] = client.get(url).json()["csrf"]
    assert client.post(url, dict(creds, password="invalid")).status_code == 401
    assert client.post(url, creds).status_code == 200
    return client


def test_identity(api, user):
    assert api.get("/api/meta/").status_code == 200
    assert api.post("/api/session/", {"action": "refresh"}).status_code == 200
    token = api.cookies["access"].value
    assert api.post("/api/session/", {"action": "logout"}).status_code == 200
    api.cookies["access"] = token
    assert api.get("/api/meta/").status_code == 401


def test_scope(api, user):
    other = M.Company.objects.create(code="B", name="Other")
    cat = M.ContactCategory.objects.create(company=other, name="Private")
    url = "/api/records/contactcategory/"
    assert api.get(url).json()["count"] == 0
    assert api.get(url + str(cat.pk) + "/").status_code == 404
    assert (
        api.post(
            "/api/records/contact/", dict(category=cat.pk, name="Private", mobile="123")
        ).status_code
        == 400
    )
    ok = api.post(url, dict(name="Clients", company=other.pk))
    assert ok.status_code == 201, ok.content
    assert M.ContactCategory.objects.get(name="Clients").company == user.company
    obj = url + str(ok.json()["id"]) + "/"
    for code in [200, 400]:
        assert (
            api.patch(
                obj, dict(name="Fans", revision=1), content_type="application/json"
            ).status_code
            == code
        )
    assert api.delete(obj).status_code == 200
    user.role.administrator = False
    user.role.save()
    assert api.get(url).status_code == 403
    assert api.get("/api/report/?name=Booking%20report").status_code == 403


def test_report(api, user):
    save(user, "menuCategory".lower(), dict(name="Main"))
    save(
        user,
        "dish",
        dict(
            name="Rice",
            category=M.MenuCategory.objects.first().pk,
            gujarati="ભાત",
            hindi="चावल",
        ),
    )
    for lang, label in [("gu", "ભાત"), ("hi", "चावल")]:
        url = "/api/report/?name=Menu%20catalog&language=" + lang
        assert label in api.get(url).json()["values"][0]
        pdf = api.get(url + "&file=pdf")
        assert pdf.content.startswith(b"%PDF")
        assert (
            load_workbook(io.BytesIO(api.get(url + "&file=xlsx").content))
            .active["A2"]
            .value
            == label
        )


def test_public(api, user):
    link = save(user, "link", dict(expires=timezone.now() + timezone.timedelta(days=1)))
    url = "/api/public/" + link.token + "/"
    assert (
        api.post(
            url,
            dict(
                name="Test",
                mobile="123",
                date="2027-12-31",
                venue="A",
                event="Lunch",
                status="Converted",
            ),
        ).status_code
        == 201
    )
    assert M.Inquiry.objects.first().status == "New"
    link.active = False
    link.save()
    assert api.get(url).status_code == 404


def test_cross_tenant_many_to_many_and_admin(api, user):
    other = M.Company.objects.create(code="Other", name="B")
    dish = M.Dish.objects.create(
        company=other,
        name="Private",
        category=M.MenuCategory.objects.create(company=other, name="A"),
    )
    category = save(user, "menucategory", dict(name="A"))
    assert (
        api.post(
            "/api/records/dish/",
            dict(name="Test", category=category.pk, served_with=[dish.pk]),
            content_type="application/json",
        ).status_code
        == 400
    )
    assert (
        api.patch(
            f"/api/records/account/{user.pk}/",
            dict(is_active=False),
            content_type="application/json",
        ).status_code
        == 400
    )
    user.refresh_from_db()
    assert user.is_active


def test_public_expiry_and_safe_template(api, user):
    template = save(
        user,
        "template",
        dict(
            name="A",
            kind="Terms",
            body='<script>alert(1)</script><p onclick="bad()">Safe</p>',
        ),
    )
    assert template.body == "<p>Safe</p>"
    link = M.Link.objects.create(
        company=user.company, expires=timezone.now() - timezone.timedelta(minutes=1)
    )
    assert api.get("/api/public/" + link.token + "/").status_code == 404
    assert (
        api.post("/api/actions/book/", {}, content_type="application/json").status_code
        == 400
    )


def test_all_report_selectors(api, user):
    from .reports import REPORTS

    for title in REPORTS:
        response = api.get("/api/report/", {"name": title})
        assert response.status_code == 200 and response.json()["title"] == title


def test_create_user_and_relative_links(api, user):
    role = M.Role.objects.create(
        company=user.company, name="Reader", rights={"contact": ["view"]}
    )
    payload = {
        "role": role.pk,
        "handle": "guest",
        "password": secrets.token_urlsafe(26),
        "is_active": True,
    }
    response = api.post(
        "/api/records/account/", payload, content_type="application/json"
    )
    assert response.status_code == 201, response.content
    assert "password" not in response.json()
    assert not M.Audit.objects.filter(details__icontains=payload["password"]).exists()
    assert (
        api.post(
            "/api/records/material/",
            {
                "file": __import__(
                    "django.core.files.uploadedfile", fromlist=["SimpleUploadedFile"]
                ).SimpleUploadedFile("bad.xlsx", b"bad")
            },
        ).status_code
        == 400
    )


def test_export_requires_matching_report_rights(api, user):
    user.role.administrator = False
    user.role.reports = {"Booking report": ["view"]}
    user.role.save()
    url = "/api/report/?name=Booking%20report"
    assert api.get(url).status_code == 200
    for fmt in ["pdf", "xlsx"]:
        assert api.get(url + "&file=" + fmt).status_code == 403
    for fmt in ["html", "text", "PDF", ""]:
        assert api.get(url + "&file=" + fmt).status_code == 400
    user.role.reports["Booking report"].append("print")
    user.role.save()
    assert api.get(url + "&file=pdf").content.startswith(b"%PDF")
    assert api.get(url + "&file=xlsx").status_code == 403


def test_invalid_session_fields(api):
    for payload in [
        {"handle": None},
        {"action": "reset", "id": "a"},
        {"action": "unknown"},
    ]:
        assert (
            api.post(
                "/api/session/", payload, content_type="application/json"
            ).status_code
            == 400
        )


def test_supplier_batch_history(api, user):
    def add(k, **kw):
        return save(user, k, kw)

    supplier = add(
        "contact",
        name="Farm",
        mobile="9876543212",
        category=add("contactcategory", name="Supplier").pk,
    )
    unit = add("unit", name="Kilogram", symbol="kg")
    category = add("materialcategory", name="Produce")
    materials = [
        add("material", name=n, category=category.pk, unit=unit.pk, rate=20)
        for n in ["Peas", "Beans"]
    ]
    batch = dict(
        key="supplierrate",
        items=[dict(id=m.pk, revision=m.revision) for m in materials],
        values=dict(rate="32.50", supplier=supplier.pk, effective="2026-01-01"),
    )

    def post():
        return api.post("/api/actions/bulk/", batch, content_type="application/json")

    batch["preview"] = post().json()
    assert len(batch["preview"]) == 2 and not M.SupplierRate.objects.exists()
    batch["apply"] = True
    assert post().status_code == 200
    assert post().status_code == 400
    assert M.SupplierRate.objects.count() == 2
    assert M.Material.objects.filter(rate=20).count() == 2
