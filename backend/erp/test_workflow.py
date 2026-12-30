import pytest
from rest_framework.exceptions import ValidationError

from .catalog import save, scope
from .operations import (
    D,
    M,
    balance,
    booking,
    estimate,
    issue,
    payment,
    procurement,
    sync,
    transition,
)


def test_workflow(user):
    from rest_framework.test import APIClient

    api = APIClient()
    api.force_authenticate(user)

    def add(k, **kw):
        return save(user, k, kw)

    c = user.company
    today = M.timezone.localdate()
    customer = add(
        "contact",
        name="Ada",
        mobile="9876543210",
        category=add("contactcategory", name="Customers").pk,
    )
    kg = add("unit", name="Kilogram", symbol="kg")
    mat = add(
        "material",
        name="Rice",
        category=add("materialcategory", name="Grain").pk,
        rate="50",
        unit=kg.pk,
    )
    dish = add("dish", name="Pulao", category=add("menucategory", name="Rice").pk)
    recipe = add("recipe", dish=dish.pk)
    add("ingredient", recipe=recipe.pk, material=mat.pk, unit=kg.pk, quantity=10)
    pack = add("package", name="Veg", price=300)
    add("packageitem", package=pack.pk, category=dish.category_id, selected=[dish.pk])
    inquiry = add(
        "inquiry",
        name="Ada",
        mobile=customer.mobile,
        event="Birthday",
        date=today,
        venue="Hall",
    )
    meal = dict(
        date=today,
        meal_type=add(
            "mealtype", name="Lunch", start_time="12:00", end_time="14:00"
        ).pk,
        time="12:00",
        guests=20,
        price=300,
        package=pack.pk,
    )
    o = booking(
        user,
        dict(
            name="Party",
            start=today,
            end=today,
            venue="Hall",
            customer=customer.pk,
            event_type=add("eventtype", name="Birthday").pk,
            source=inquiry.pk,
            meals=[meal, dict(meal, time="15:00")],
            tax=add("tax", name="GST", cgst="2.5", sgst="2.5").pk,
        ),
    )
    assert scope(c, "selection").count() == 2
    with pytest.raises(ValidationError):
        transition(user, o, "Completed")
    transition(user, o, "Confirmed")
    preview = api.post("/api/actions/sync/", {"id": o.pk}, format="json").json()
    assert len(preview) == 2
    mat.rate = 51
    mat.save()
    stale = api.post(
        "/api/actions/sync/",
        {"id": o.pk, "preview": preview, "apply": True},
        format="json",
    )
    assert stale.status_code == 400 and "Preview again" in str(stale.json())
    assert not scope(c, "requirement").exists()
    mat.rate = 50
    mat.save()
    assert len(sync(user, o, True)) == 2
    assert sync(user, o, True) == []
    line = scope(c, "requirement").first()
    add("supplierrate", material=mat.pk, supplier=customer.pk, rate=60, effective=today)
    line.godown = add("godown", name="Approved store")
    line.supplier = customer
    line.approved = True
    line.reason = "Reserve"
    line.quantity = 3
    line.save()
    sync(user, o, True)
    line.refresh_from_db()
    assert line.supplier == customer and line.godown.name == "Approved store"
    assert line.rate == 60
    assert line.quantity == 3 and scope(c, "requirement").count() == 2
    staff = add("staffing", meal=line.meal_id, rate=100)
    staff.approved = True
    staff.save()
    assert D(estimate(o)["cost"]) == 380
    quote = issue(user, o, "Quotation")
    payment(user, quote, dict(kind="Advance", amount="75.00"))
    doc = issue(user, o, "Invoice")
    assert D(doc.snapshot["total"]) == 12600
    payment(user, doc, dict(kind="Payment", amount="100.00"))
    assert balance(doc)["balance"] == 12425
    assert scope(c, "invoiceitem").filter(document=doc).count() == 2
    assert scope(c, "menuversion").count() == 2
    payment(user, doc, dict(kind="Refund", amount="75.00"))
    assert balance(doc)["balance"] == 12500
    for status in M.STATES[4:8]:
        transition(user, o, status)
    mat.rate = 300
    mat.save()
    assert D(estimate(o)["cost"]) == 380
    for name, expected in [("Booking report", "Completed"), ("Invoice", "12500")]:
        result = api.get("/api/report/", {"name": name, "order": o.pk})
        assert result.status_code == 200 and expected in str(result.json()["values"])
    p = add("purchase", supplier=customer.pk)
    add("purchaseline", purchase=p.pk, material=mat.pk, quantity=2, rate=50)
    with pytest.raises(ValidationError):
        procurement(user, p, "receive")
    procurement(user, p, "approve")
    procurement(user, p, "receive")
    with pytest.raises(ValidationError):
        procurement(user, p, "receive")
    assert scope(c, "movement").count() == 1


def test_overnight_staffing(user):
    from datetime import timedelta

    def add(k, **kw):
        return save(user, k, kw)

    person = add(
        "contact",
        name="Raj",
        mobile="9876543211",
        category=add("contactcategory", name="Staff").pk,
    )
    day = M.timezone.localdate()
    tomorrow = day + timedelta(days=1)
    meal = dict(
        meal_type=add(
            "mealtype", name="Dinner", start_time="19:00", end_time="23:00"
        ).pk,
        guests=10,
        price=300,
    )
    order = booking(
        user,
        dict(
            name="Wedding",
            start=day,
            end=tomorrow,
            venue="Hall",
            customer=person.pk,
            event_type=add("eventtype", name="Wedding").pk,
            meals=[
                dict(meal, date=day, time="20:00"),
                dict(meal, date=tomorrow, time="03:00"),
            ],
        ),
    )
    first, second = scope(user.company, "meal").filter(order=order).order_by("date")
    night = add("shift", name="Night", start_time="20:00", end_time="02:00")
    early = add("shift", name="Early", start_time="01:00", end_time="04:00")
    later = add("shift", name="Later", start_time="02:00", end_time="05:00")
    add("staffing", meal=first.pk, people=[person.pk], shift=night.pk)
    with pytest.raises(ValidationError, match="already assigned"):
        add("staffing", meal=second.pk, people=[person.pk], shift=early.pk)
    job = add("staffing", meal=second.pk, people=[person.pk], shift=later.pk)
    with pytest.raises(ValidationError, match="already assigned"):
        save(user, "staffing", dict(revision=job.revision, shift=early.pk), job)
