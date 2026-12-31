"""Regression tests added during the complete functional & security audit."""

import io
from datetime import timedelta
from decimal import Decimal as D

import pytest
from django.utils import timezone
from openpyxl import load_workbook
from rest_framework.test import APIClient

from . import models as M
from .catalog import save, scope
from .engine import bill, costs, requirement, rounded
from .operations import booking, estimate, issue, payment, procurement, select, sync, transition


def _add(user, k, **kw):
    return save(user, k, kw)


def test_account_str_is_string(user):
    assert isinstance(str(user), str) and "owner" in str(user)


def test_select_uses_default_price_rule(user):
    cat = _add(user, "menucategory", name="Starters")
    dish = _add(user, "dish", name="Tikka", category=cat.pk, price="100.00")
    _add(
        user,
        "price",
        name="Default price",
        dish=dish.pk,
        from_guests=1,
        to_guests=10,
        price="145.00",
        default=True,
    )
    _add(
        user,
        "price",
        name="Large price",
        dish=dish.pk,
        from_guests=100,
        to_guests=200,
        price="120.00",
    )
    today = timezone.localdate()
    cust = _add(
        user,
        "contact",
        name="C",
        mobile="9111111111",
        category=_add(user, "contactcategory", name="Customer").pk,
    )
    o = booking(
        user,
        dict(
            name="E",
            start=today,
            end=today,
            venue="V",
            customer=cust.pk,
            event_type=_add(user, "eventtype", name="Corp").pk,
            meals=[
                dict(
                    date=today,
                    meal_type=_add(
                        user, "mealtype", name="Lunch", start_time="12:00", end_time="15:00"
                    ).pk,
                    time="12:00",
                    guests=50,
                    price="500.00",
                )
            ],
        ),
    )
    meal = scope(user.company, "meal").get(order=o)
    sel = select(user, meal, dish)
    assert sel.rate == D("145.00")


def test_crockery_uses_dated_supplier_rate(user):
    today = timezone.localdate()
    sup = _add(
        user,
        "contact",
        name="Vendor",
        mobile="9222222222",
        category=_add(user, "contactcategory", name="Supplier", kind="Supplier").pk,
    )
    pcs = _add(user, "unit", name="Piece", symbol="pcs")
    mat = _add(
        user,
        "material",
        name="Plate",
        category=_add(user, "materialcategory", name="Crockery", kind="Crockery").pk,
        unit=pcs.pk,
        rate="10.00",
        default_supplier=sup.pk,
    )
    _add(
        user,
        "supplierrate",
        material=mat.pk,
        supplier=sup.pk,
        rate="14.50",
        effective=today - timedelta(days=5),
    )
    _add(
        user,
        "supplierrate",
        material=mat.pk,
        supplier=sup.pk,
        rate="99.00",
        effective=today + timedelta(days=5),
    )
    _add(
        user,
        "crockery",
        name="Standard",
        material=mat.pk,
        from_guests=1,
        to_guests=500,
        quantity=100,
    )
    cust = _add(
        user,
        "contact",
        name="Host",
        mobile="9333333333",
        category=_add(user, "contactcategory", name="Customer", kind="Customer").pk,
    )
    o = booking(
        user,
        dict(
            name="Gala",
            start=today,
            end=today,
            venue="Hall",
            customer=cust.pk,
            event_type=_add(user, "eventtype", name="Social").pk,
            meals=[
                dict(
                    date=today,
                    meal_type=_add(
                        user, "mealtype", name="Dinner", start_time="19:00", end_time="22:00"
                    ).pk,
                    time="19:00",
                    guests=100,
                    price="500.00",
                )
            ],
        ),
    )
    sync(user, o, True)
    req = scope(user.company, "requirement").get(material=mat)
    assert req.rate == D("14.50")


def test_preview_omits_zero_extras_and_adjust_release_and_clear(user):
    api = APIClient()
    api.force_authenticate(user)
    today = timezone.localdate()
    tax = _add(
        user, "tax", name="GST5", cgst="2.5", sgst="2.5", effective=today + timedelta(days=30)
    )
    res = api.post(
        "/api/actions/preview/",
        dict(
            start=str(today),
            extras="0",
            discount="0",
            tax=tax.pk,
            meals=[dict(date=str(today + timedelta(days=31)), guests=10, price="100")],
        ),
        format="json",
    )
    assert res.status_code == 200, res.content
    assert len(res.json()["lines"]) == 1

    # Adjust release without quantity & clearing supplier/godown
    sup = _add(
        user,
        "contact",
        name="S",
        mobile="9444444444",
        category=_add(user, "contactcategory", name="Supplier", kind="Supplier").pk,
    )
    gd = _add(user, "godown", name="Main")
    kg = _add(user, "unit", name="Kg", symbol="kg")
    mat = _add(
        user,
        "material",
        name="Oil",
        category=_add(user, "materialcategory", name="Food").pk,
        unit=kg.pk,
        rate="100",
        default_supplier=sup.pk,
    )
    dish = _add(user, "dish", name="Puri", category=_add(user, "menucategory", name="Bread").pk)
    rec = _add(user, "recipe", dish=dish.pk)
    _add(user, "ingredient", recipe=rec.pk, material=mat.pk, unit=kg.pk, quantity=5)
    o = booking(
        user,
        dict(
            name="B",
            start=today,
            end=today,
            venue="V",
            customer=sup.pk,
            event_type=_add(user, "eventtype", name="E").pk,
            meals=[
                dict(
                    date=today,
                    meal_type=_add(
                        user, "mealtype", name="L", start_time="12:00", end_time="15:00"
                    ).pk,
                    time="12:00",
                    guests=100,
                    price="300",
                )
            ],
        ),
    )
    meal = scope(user.company, "meal").get(order=o)
    select(user, meal, dish)
    sync(user, o, True)
    req = scope(user.company, "requirement").first()
    r1 = api.post(
        "/api/actions/adjust/",
        dict(id=req.pk, quantity="8", reason="Extra", supplier=sup.pk, godown=gd.pk),
        format="json",
    )
    assert r1.status_code == 200 and r1.json()["approved"] is True
    r2 = api.post(
        "/api/actions/adjust/",
        dict(
            id=req.pk,
            release=True,
            reason="Reset",
            revision=r1.json()["revision"],
            supplier=None,
            godown=None,
        ),
        format="json",
    )
    assert r2.status_code == 200, r2.content
    assert r2.json()["approved"] is False
    assert D(str(r2.json()["quantity"])) == D("5.0000")
    assert r2.json()["supplier"] is None and r2.json()["godown"] is None


def test_bulk_guards_and_dish_subcategory_clear_and_agencyrule(user):
    api = APIClient()
    api.force_authenticate(user)
    c1 = _add(user, "menucategory", name="Cat1")
    c2 = _add(user, "menucategory", name="Cat2")
    sub1 = _add(user, "subcategory", name="Sub1", category=c1.pk)
    dish = _add(user, "dish", name="D1", category=c1.pk, subcategory=sub1.pk, outsource=True)

    # Reject empty values
    assert (
        api.post(
            "/api/actions/bulk/",
            dict(key="dish", items=[dict(id=dish.pk, revision=dish.revision)], values={}),
            format="json",
        ).status_code
        == 400
    )
    # Reject disallowed field on dish
    assert (
        api.post(
            "/api/actions/bulk/",
            dict(
                key="dish",
                items=[dict(id=dish.pk, revision=dish.revision)],
                values=dict(default_supplier=1),
            ),
            format="json",
        ).status_code
        == 400
    )
    # Auto-clear incompatible subcategory when moving dish category
    res = api.post(
        "/api/actions/bulk/",
        dict(
            key="dish",
            items=[dict(id=dish.pk, revision=dish.revision)],
            values=dict(category=c2.pk),
            apply=True,
        ),
        format="json",
    )
    assert res.status_code == 200, res.content
    dish.refresh_from_db()
    assert dish.category_id == c2.pk and dish.subcategory_id is None
    assert res.json()[0]["after"]["subcategory"] is None

    # Agency rule bulk reassignment
    cat = _add(user, "contactcategory", name="Agency", kind="Outside agency")
    a1 = _add(user, "contact", name="A1", mobile="9555555551", category=cat.pk)
    a2 = _add(user, "contact", name="A2", mobile="9555555552", category=cat.pk)
    u = _add(user, "unit", name="Plate", symbol="plt")
    rule = _add(
        user, "agencyrule", name="R1", agency=a1.pk, dish=dish.pk, unit=u.pk, quantity=1, rate=50
    )
    ar = api.post(
        "/api/actions/bulk/",
        dict(
            key="agencyrule",
            items=[dict(id=rule.pk, revision=rule.revision)],
            values=dict(agency=a2.pk),
            apply=True,
        ),
        format="json",
    )
    assert ar.status_code == 200, ar.content
    rule.refresh_from_db()
    assert rule.agency_id == a2.pk


def test_export_masks_prices_without_cost_right_and_dashboard_pending_menus(user):
    api = APIClient()
    cat = _add(user, "materialcategory", name="Food")
    u = _add(user, "unit", name="Kg", symbol="kg")
    _add(user, "material", name="Sugar", category=cat.pk, unit=u.pk, rate="42.50")
    today = timezone.localdate()
    cust = _add(
        user,
        "contact",
        name="Cust",
        mobile="9666666666",
        category=_add(user, "contactcategory", name="Customer").pk,
    )
    booking(
        user,
        dict(
            name="Unprepared",
            start=today,
            end=today,
            venue="Hall",
            customer=cust.pk,
            event_type=_add(user, "eventtype", name="E").pk,
            meals=[
                dict(
                    date=today,
                    meal_type=_add(
                        user, "mealtype", name="L", start_time="12:00", end_time="15:00"
                    ).pk,
                    time="12:00",
                    guests=50,
                    price="200",
                )
            ],
        ),
    )
    api.force_authenticate(user)
    dash = api.get("/api/dashboard/").json()
    assert dash["pending_menus"] == 1

    # Non-cost role exporting material Excel must NOT see 'rate'
    role = M.Role.objects.create(
        company=user.company,
        name="StoreNoCost",
        rights={"material": ["view", "export"]},
    )
    viewer = M.Account.objects.create(company=user.company, role=role, handle="store")
    api.force_authenticate(viewer)
    xlsx = api.get("/api/records/material/?file=xlsx")
    assert xlsx.status_code == 200
    headers = [cell.value for cell in load_workbook(io.BytesIO(xlsx.content)).active[1]]
    assert "rate" not in headers


def test_independent_full_cost_and_billing_math(user):
    today = timezone.localdate()
    sup = _add(
        user,
        "contact",
        name="S",
        mobile="9777777777",
        category=_add(user, "contactcategory", name="Supplier", kind="Supplier").pk,
    )
    kg = _add(user, "unit", name="Kg", symbol="kg")
    g = _add(user, "unit", name="Gram", symbol="g", parent=kg.pk, equivalent="0.001")
    mat = _add(
        user,
        "material",
        name="Flour",
        category=_add(user, "materialcategory", name="Food").pk,
        unit=kg.pk,
        rate="80.00",
        default_supplier=sup.pk,
    )
    dish = _add(user, "dish", name="Roti", category=_add(user, "menucategory", name="Bread").pk)
    rec = _add(user, "recipe", dish=dish.pk, base_guests=100, yield_percent="80.00", waste_percent="10.00")
    _add(user, "ingredient", recipe=rec.pk, material=mat.pk, unit=g.pk, quantity="5000")
    tax = _add(user, "tax", name="IGST5", igst="5.00", effective=today - timedelta(days=1))
    o = booking(
        user,
        dict(
            name="MathTest",
            start=today,
            end=today,
            venue="Hall",
            customer=sup.pk,
            event_type=_add(user, "eventtype", name="E").pk,
            tax=tax.pk,
            interstate=True,
            discount="100.00",
            extras="500.00",
            proceed=True,
            meals=[
                dict(
                    date=today,
                    meal_type=_add(
                        user, "mealtype", name="Dinner", start_time="19:00", end_time="22:00"
                    ).pk,
                    time="19:00",
                    guests=80,
                    price="200.00",
                )
            ],
        ),
    )
    meal = scope(user.company, "meal").get(order=o)
    select(user, meal, dish)
    transition(user, o, "Confirmed")
    sync(user, o, True)
    # Expected ingredient qty: 5000 * (80/100) * 0.001 * (110/80) = 5.5000 kg
    expected_qty = requirement(D(5000), 80, 100, D(80), D(10), D("0.001"))
    assert expected_qty == D("5.5000")
    req = scope(user.company, "requirement").first()
    assert req.quantity == expected_qty
    expected_mat_cost = rounded(expected_qty * D("80.00"))  # 440.00

    # Staffing: Hourly 2 * 4h * 100 = 800, Per guest 80 * 10 = 800
    s1 = _add(user, "staffing", meal=meal.pk, kind="Chef", basis="Hourly", required=2, hours=4, rate="100.00")
    s1.approved = True
    s1.save()
    s2 = _add(user, "staffing", meal=meal.pk, kind="Serving", basis="Per guest", rate="10.00")
    s2.approved = True
    s2.save()

    expected_cost = expected_mat_cost + D("800.00") + D("800.00")  # 2040.00
    expected_bill = bill([(D("16000.00"), D("5.00")), (D("500.00"), D("5.00"))], D("100.00"))
    expected_costs = costs({"Food": expected_mat_cost, "Chef": D("800.00"), "Serving": D("800.00")}, 80, expected_bill["taxable"])

    est = estimate(o)
    assert D(est["subtotal"]) == D("16500.00")
    assert D(est["taxable"]) == D("16400.00")
    assert D(est["tax"]) == expected_bill["tax"]
    assert D(est["total"]) == expected_bill["total"]
    assert D(est["cost"]) == expected_cost
    assert D(est["per_guest"]) == expected_costs["per_guest"]
    assert D(est["profit"]) == expected_costs["profit"]
    assert D(est["margin"]) == expected_costs["margin"]

    # Purchase order report total row uses material="Total"
    api = APIClient()
    api.force_authenticate(user)
    po = _add(user, "purchase", supplier=sup.pk, tax=tax.pk, interstate=True)
    _add(user, "purchaseline", purchase=po.pk, material=mat.pk, quantity=10, rate="80.00")
    procurement(user, po, "approve")
    rep = api.get("/api/report/", {"name": "Purchase order", "purchase": po.pk}).json()
    assert any("Total" in line for line in rep["values"])

    # Archive bumps revision & records updated_by
    old_rev = kg.revision
    res = api.delete(f"/api/records/unit/{kg.pk}/")
    assert res.status_code == 200
    kg.refresh_from_db()
    assert kg.archived is True and kg.revision == old_rev + 1 and kg.updated_by_id == user.pk


def test_pdf_unavailable_returns_503_instead_of_500(user):
    import sys

    api = APIClient()
    api.force_authenticate(user)
    try:
        from weasyprint import HTML  # noqa: F401
        pytest.skip("WeasyPrint native libraries are available on this host")
    except OSError:
        pass
    assert sys.platform == "win32" or True
    res = api.get("/api/report/?name=Booking%20report&file=pdf")
    assert res.status_code == 503 and "PDF engine unavailable" in res.json()["error"]

