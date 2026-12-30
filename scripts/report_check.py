"""Exercise preview, PDF and Excel on a local synthetic order using Django's test client."""

import io
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django

django.setup()
from django.conf import settings
from openpyxl import load_workbook
from rest_framework.test import APIClient
from erp.models import Account, Order
from erp.reports import REPORTS

if not settings.LOCAL_DEV:
    raise SystemExit("Use only the development seed.")
client = APIClient(HTTP_HOST="localhost")
admin = Account.objects.get(company__code="SAFFRON", handle="admin")
client.force_authenticate(admin)
from django.db import transaction
from django.utils import timezone
from erp import operations as ops, models as m
from erp.catalog import scope


with transaction.atomic():
    c = admin.company

    def add(model, **kwargs):
        return model.objects.create(company=c, **kwargs)

    today = timezone.localdate()
    customer = scope(c, "contact").first()
    vendor = scope(c, "contact").filter(category__kind="Supplier").first()
    partner = scope(c, "contact").filter(category__kind="Outside agency").first()
    order = add(
        Order,
        name="Verification lunch",
        customer=customer,
        event_type=scope(c, "eventtype").first(),
        start=today,
        end=today,
        venue="Test hall",
        status="Confirmed",
    )
    meal = add(
        m.Meal,
        order=order,
        meal_type=scope(c, "mealtype").first(),
        date=today,
        time="12:00",
        price=30,
        guests=100,
    )
    dish = scope(c, "dish").get(name="Dhokla")
    add(
        m.Selection,
        meal=meal,
        dish=dish,
        recipe=scope(c, "recipe").filter(dish=dish).first(),
    )
    add(
        m.Selection,
        meal=meal,
        dish=scope(c, "dish").get(name="Jeera rice"),
        agency=partner,
        mode="Outsourced",
        agency_rate=2,
    )
    add(m.Staffing, meal=meal, kind="Chef", approved=True, rate=100)
    add(m.Package, name="Report QA package", price=30)
    material = scope(c, "material").first()
    add(
        m.Crockery,
        name="Report QA crockery",
        material=material,
        quantity=100,
        from_guests=50,
        to_guests=100,
    )
    ops.sync(admin, order, True)
    add(
        m.Requirement,
        meal=meal,
        category="Fixed",
        material=material,
        name="Fixed item",
        quantity=1,
        rate=5,
    )
    for kind in ["Quotation", "Proforma invoice", "Invoice"]:
        doc = ops.issue(admin, order, kind)
    ops.payment(admin, doc, {"amount": "20.00", "kind": "Advance"})
    purchase = add(m.Purchase, supplier=vendor)
    add(m.PurchaseLine, purchase=purchase, material=material, quantity=5, rate=20)
    ops.procurement(admin, purchase, "approve")
    for name in REPORTS:
        params = {"name": name, "order": order.pk}
        response = client.get("/api/report/", params)
        assert response.status_code == 200, (name, response.status_code)
        preview = response.json()
        assert preview["values"], name
        if name == "Invoice":
            assert "3,000" in str(preview["values"]) or "3000" in str(preview["values"])
        if name == "Purchase order":
            assert "100.00" in str(preview["values"])
        workbook = client.get("/api/report/", dict(params, file="xlsx"))
        sheet = load_workbook(io.BytesIO(workbook.content)).active
        if preview["columns"]:
            assert [cell.value for cell in sheet[1]] == preview["columns"], name
            assert sheet.max_row == len(preview["values"]) + 1, name
        pdf = client.get("/api/report/", dict(params, file="pdf"))
        if (
            name in ("Invoice", "Customer menu", "Purchase order")
            and os.getenv("REPORT_SAMPLES") == "1"
        ):
            sample = ROOT / ".local" / (name.lower().replace(" ", "-") + ".pdf")
            sample.write_bytes(pdf.content)
        assert pdf.content.startswith(b"%PDF-") and b"%%EOF" in pdf.content[-32:], name
        print(
            f"{name} · {len(preview['values'])} rows · {len(pdf.content)} PDF bytes",
            flush=True,
        )
    print(f"{len(REPORTS)} selectors passed")
    transaction.set_rollback(True)
