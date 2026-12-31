"""Called with the tenant write lock held by the API."""

import json
from collections import defaultdict
from decimal import Decimal as D

from . import engine as E
from . import models as M
from .catalog import editable, get, row, save, scope
from .security import gate, log, require


def plain(data):
    return json.loads(json.dumps(data, default=str))


def children(o, k):
    return (
        scope(o.company, k, True)
        .filter(
            **(
                {"order": o}
                if k == "meal"
                else {"meal__order": o, "meal__active": True, "meal__archived": False}
            )
        )
        .order_by("pk")
    )


def rate(tax, interstate, date):
    if not tax:
        return D(0)
    require(tax.active and date >= tax.effective, "Tax not effective for this date")
    return tax.igst if interstate else tax.cgst + tax.sgst


def sale(o, meals):
    lines = [
        (m.price * m.guests, rate(m.tax or o.tax, o.interstate, m.date)) for m in meals
    ]
    if o.extras:
        lines.append((o.extras, rate(o.tax, o.interstate, o.start)))
    return E.bill(lines, o.discount)


def estimate(o):
    if o.final:
        return dict(o.final)
    meals = list(children(o, "meal").select_related("meal_type", "tax"))
    totals = sale(o, meals)
    bymeal = {m.pk: defaultdict(D) for m in meals}
    for r in children(o, "requirement"):
        if r.meal_id in bymeal:
            bymeal[r.meal_id][r.category] += E.rounded(r.quantity * r.rate)
    for r in children(o, "staffing").filter(approved=True).select_related("meal"):
        factor = {
            "Hourly": r.hours * r.required,
            "Shift": r.required,
            "Fixed": 1,
            "Per guest": r.meal.guests,
        }[r.basis]
        if r.meal_id in bymeal:
            bymeal[r.meal_id][r.kind] += E.rounded(factor * r.rate)
    allcost = defaultdict(D)
    for m, line in zip(meals, totals["lines"]):
        line.update(
            name=m.meal_type.name,
            guests=m.guests,
            price=m.price,
            date=m.date,
            **E.costs(bymeal[m.pk], m.guests, line["taxable"]),
        )
        for k, v in bymeal[m.pk].items():
            allcost[k] += v
    if o.extras:
        totals["lines"][-1]["name"] = "Extras"
    totals.update(E.costs(allcost, sum(m.guests for m in meals), totals["taxable"]))
    return plain(totals)


def material_rate(c, mat, supplier, day, override=None):
    if override is not None:
        return override
    sr = (
        scope(c, "supplierrate", True)
        .filter(material=mat, supplier=supplier, effective__lte=day)
        .order_by("-effective", "-id")
        .first()
    )
    return sr.rate if sr else mat.rate


def proposed(o, current):
    c = o.company
    rules = scope(c, "ratio", True)
    result = []
    for meal in children(o, "meal"):
        for s in (
            scope(c, "selection", True)
            .filter(meal=meal)
            .select_related("dish", "recipe")
        ):
            guests = s.persons or max(
                1, int(E.rounded(D(meal.guests) * (100 + s.adjustment) / 100, "1"))
            )
            base = dict(
                meal=meal, selection=s, godown=s.godown, required_at=s.preparation
            )
            if s.mode == "Outsourced":
                rules_for_agency = E.matching(
                    guests,
                    scope(c, "agencyrule", True).filter(dish=s.dish, agency=s.agency),
                )
                rule = rules_for_agency[0] if rules_for_agency else None
                result.append(
                    dict(
                        **base,
                        name=s.dish.name,
                        category="Outsourced",
                        agency=s.agency,
                        unit=rule.unit.symbol if rule else "guest",
                        calculated=rule.quantity if rule else D(guests),
                        rate=rule.rate if rule else s.agency_rate,
                    )
                )
                continue
            recipe = s.recipe or scope(c, "recipe", True).filter(dish=s.dish).first()
            require(recipe, f"Add a recipe for {s.dish.name}")
            ingredients = (
                scope(c, "ingredient", True)
                .filter(recipe=recipe, from_guests__lte=guests, to_guests__gte=guests)
                .select_related(
                    "unit",
                    "material__unit",
                    "material__default_supplier",
                    "material__category",
                )
            )
            require(
                ingredients.exists(),
                f"No ingredients for {s.dish.name} at {guests} guests",
            )
            for i in ingredients:
                mat = i.material
                existing = current.get((meal.pk, s.pk, mat.pk))
                supplier = (
                    existing.supplier
                    if existing and existing.approved
                    else mat.default_supplier
                )
                amount = E.requirement(
                    i.quantity * s.quantity,
                    E.applicable(guests, rules),
                    recipe.base_guests,
                    recipe.yield_percent,
                    recipe.waste_percent,
                    E.conversion(i.unit, mat.unit),
                    i.fixed or mat.fixed,
                )
                result.append(
                    dict(
                        **base,
                        name=mat.name,
                        material=mat,
                        category="Fixed" if mat.fixed else mat.category.name,
                        unit=mat.unit.symbol,
                        supplier=supplier,
                        calculated=amount,
                        rate=material_rate(c, mat, supplier, meal.date, i.rate),
                    )
                )
        for rule in E.matching(meal.guests, scope(c, "crockery", True), "material_id"):
            mat = rule.material
            existing = current.get((meal.pk, None, mat.pk))
            supplier = (
                existing.supplier
                if existing and existing.approved
                else mat.default_supplier
            )
            result.append(
                dict(
                    meal=meal,
                    selection=None,
                    material=mat,
                    category="Crockery",
                    supplier=supplier,
                    name=mat.name,
                    unit=mat.unit.symbol,
                    calculated=rule.quantity,
                    rate=material_rate(c, mat, supplier, meal.date),
                )
            )
    return result


def sync(user, o, apply=False):
    editable(o)
    current = {
        (x.meal_id, x.selection_id, x.material_id): x
        for x in children(o, "requirement").exclude(
            category="Additional", selection=None
        )
    }
    changes = []
    for values in proposed(o, current):
        key = tuple(
            getattr(values.get(k), "pk", None)
            for k in ("meal", "selection", "material")
        )
        old = current.pop(key, None)
        obj = old or M.Requirement(company=o.company, created_by=user)
        before = obj.quantity if old else None
        if old and obj.approved:
            values["quantity"] = before
            for field in ("supplier", "godown", "required_at"):
                values[field] = getattr(obj, field)
        else:
            values["quantity"] = values["calculated"]
        if old and all(getattr(obj, n) == v for n, v in values.items()):
            continue
        changes.append(
            dict(
                name=values["name"],
                before=before,
                after=values["quantity"],
                calculated=values["calculated"],
                meal_id=key[0],
                selection_id=key[1],
                material_id=key[2],
                supplier_id=getattr(values.get("supplier"), "pk", None),
                godown_id=getattr(values.get("godown"), "pk", None),
                required_at=values.get("required_at"),
                revision=old.revision if old else None,
                previous_rate=old.rate if old else None,
                rate=values["rate"],
                approved=bool(old and old.approved),
                unit=values["unit"],
                meal=values["meal"].meal_type.name,
                previous_supplier=old.supplier.name if old and old.supplier else "",
                supplier=values["supplier"].name if values.get("supplier") else "",
            )
        )
        if apply:
            for n, v in values.items():
                setattr(obj, n, v)
            obj.updated_by = user
            obj.revision += 1
            obj.save()
    for r in current.values():
        require(
            not r.approved, "Remove the approved override before replacing its source"
        )
        changes.append(
            dict(
                name=r.name, before=r.quantity, after=None, id=r.pk, revision=r.revision
            )
        )
        if apply:
            r.archived = True
            r.save()
    if apply:
        for s in children(o, "selection").filter(recipe=None, mode="In-house"):
            s.recipe = scope(o.company, "recipe", True).filter(dish=s.dish).first()
            s.save()
        o.synced = True
        o.save()
        log(user, o, "synchronize", plain(changes))
        if changes:
            version_cost(user, o)
    return plain(changes)


def transition(user, o, status, reason=""):
    before = o.status
    require(before not in M.STATES[-2:], "Order closed")
    if status == "Cancelled":
        require(reason.strip(), "Cancellation reason required")
        invoice = scope(o.company, "document").filter(order=o, kind="Invoice").first()
        require(
            not invoice or balance(invoice)["credits"] == D(invoice.snapshot["total"]),
            "Refund payments and apply a cancellation credit before cancelling",
        )
        require(
            order_payments(o)[0] == 0, "Refund remaining payments before cancelling"
        )
    else:
        require(
            status == M.STATES[M.STATES.index(before) + 1], "Invalid status transition"
        )
        meals = children(o, "meal")
        require(meals.exists(), "Add a meal first")
        if M.STATES.index(status) >= 3:
            for meal in meals:
                require(
                    children(o, "selection").filter(meal=meal).exists(),
                    "Select dishes for every meal",
                )
        if status in ["Ready", "In progress", "Completed"]:
            require(o.synced, "Synchronize requirements first")
        if status == "Completed":
            consume_reservations(user, o)
            o.final = version_cost(user, o, True).totals
    if status == "Cancelled":
        release_reservations(user, o)
    o.status = status
    o.revision += 1
    o.updated_by = user
    o.save()
    log(user, o, "transition", dict(before=before, status=status, reason=reason))


def booking(user, data):
    c = user.company
    inquiry = None
    if data.get("source"):
        gate(user, "inquiry", "edit")
        inquiry = get(c, "inquiry", data["source"])
        editable(inquiry)
    if data.get("new_contact"):
        data["customer"] = save(user, "contact", data["new_contact"]).pk
    o = save(user, "order", data)
    require(data.get("meals"), "Add at least one meal")
    for meal in data["meals"]:
        m = save(user, "meal", dict(meal, order=o.pk))
        if m.package:
            for item in scope(c, "packageitem", True).filter(package=m.package):
                for dish in item.selected.all():
                    select(user, m, dish)
    sale(o, children(o, "meal"))
    if inquiry:
        o.inquiry = inquiry
        inquiry.status = "Converted"
        inquiry.save()
        log(user, inquiry, "converted", dict(order=o.pk))
    o.refresh_from_db()
    if inquiry or data.get("proceed"):
        for status in M.STATES[1:3]:
            transition(user, o, status)
    else:
        o.save()
    return o


def select(user, m, dish):
    rules = E.matching(
        m.guests, scope(user.company, "price", True).filter(dish=dish)
    )
    rule = rules[0] if rules else None
    return save(
        user,
        "selection",
        dict(
            meal=m.pk,
            dish=dish.pk,
            rate=str(rule.price if rule else dish.price),
            chef=dish.chef_id,
            kitchen=dish.kitchen_id,
            godown=dish.godown_id,
        ),
    )


def procurement(user, p, action):
    c = user.company
    lines = scope(c, "purchaseline", True).filter(purchase=p)
    require(lines.exists(), "Add purchase lines")
    if action == "approve":
        require(p.status == "Pending", "Already approved")
        p.totals = plain(
            E.bill(
                [
                    (i.quantity * i.rate, rate(p.tax, p.interstate, p.date.date()))
                    for i in lines
                ],
                p.discount,
            )
        )
        p.status = "Approved"
    else:
        require(p.status == "Approved", "Approve once before receiving")
        for i in lines:
            M.Movement.objects.create(
                company=c,
                line=i,
                material=i.material,
                quantity=i.quantity,
                created_by=user,
            )
        p.status = "Received"
    p.revision += 1
    p.save()
    log(user, p, action, p.totals)


def issue(user, o, kind):
    require(
        kind in ["Quotation", "Proforma invoice", "Invoice"]
        and o.status != "Cancelled",
        "Invalid document",
    )
    if kind == "Invoice":
        require(
            o.synced and o.status in M.STATES[3:8],
            "Confirm and synchronize before invoicing",
        )
        require(
            not scope(o.company, "document").filter(order=o, kind="Invoice").exists(),
            "Invoice already issued",
        )
        o.final = version_cost(user, o, True).totals
        require(
            order_payments(o)[0] <= D(o.final["total"]),
            "Refund excess advances before issuing an invoice",
        )
        o.save()
    snapshot = estimate(o)
    snapshot.update(
        customer=o.customer.name, event=o.name, venue=o.venue, date=str(o.start)
    )
    n = scope(o.company, "document").count() + 1
    doc = M.Document.objects.create(
        company=o.company,
        created_by=user,
        order=o,
        kind=kind,
        number=f"{kind[0]}-{n:06}",
        snapshot=snapshot,
    )
    for item in snapshot["lines"]:
        M.InvoiceItem.objects.create(
            company=o.company,
            document=doc,
            created_by=user,
            **{
                k: item[k]
                for k in ["name", "guests", "price", "total", "taxable", "tax"]
                if k in item
            },
        )
    log(user, doc, "issued", snapshot)
    return doc


def order_payments(order):
    paid = credits = D(0)
    for p in scope(order.company, "payment").filter(document__order=order):
        if p.kind == "Cancellation credit":
            credits += p.amount
        else:
            paid += p.amount * (-1 if p.kind == "Refund" else 1)
    return paid, credits


def balance(doc):
    paid, credits = order_payments(doc.order)
    return dict(
        paid=paid, credits=credits, balance=D(doc.snapshot["total"]) - paid - credits
    )


def payment(user, doc, data):
    require(doc.order.status != "Cancelled", "Closed order")
    if doc.kind != "Invoice":
        require(
            data.get("kind") in ("Advance", "Refund"),
            "Payments and credits require an invoice",
        )
        require(
            not scope(doc.company, "document")
            .filter(order=doc.order, kind="Invoice")
            .exists(),
            "Record this payment against the invoice",
        )
    p = M.Payment(
        company=user.company,
        document=doc,
        created_by=user,
        kind=data.get("kind"),
        amount=data.get("amount"),
        reference=data.get("reference", ""),
    )
    p.full_clean()
    b = balance(doc)
    require(
        p.amount <= (b["paid"] if p.kind == "Refund" else b["balance"]),
        "Amount exceeds available balance",
    )
    p.save()
    log(user, p, p.kind, plain(balance(doc)))
    return p


def version_menu(user, meal):
    snapshot = [
        plain(row(x)) for x in scope(user.company, "selection", True).filter(meal=meal)
    ]
    return M.MenuVersion.objects.create(
        meal=meal, company=user.company, created_by=user, snapshot=snapshot
    )


def version_cost(user, o, final=False):
    totals = estimate(o)
    return M.CostSnapshot.objects.create(
        order=o, company=o.company, created_by=user, final=final, totals=totals
    )


def material_stock(company, material_ids=None):
    """Single source of truth for received, reserved, consumed and available inventory."""
    mov_q = scope(company, "movement")
    res_q = scope(company, "stockreservation").filter(released=False)
    if material_ids is not None:
        mov_q = mov_q.filter(material_id__in=material_ids)
        res_q = res_q.filter(material_id__in=material_ids)
    data = defaultdict(
        lambda: dict(received=D(0), reserved=D(0), consumed=D(0), available=D(0))
    )
    for row_item in mov_q.values("material_id", "quantity"):
        data[row_item["material_id"]]["received"] += row_item["quantity"]
    for row_item in res_q.values("material_id", "quantity", "consumed"):
        if row_item["consumed"]:
            data[row_item["material_id"]]["consumed"] += row_item["quantity"]
        else:
            data[row_item["material_id"]]["reserved"] += row_item["quantity"]
    for bucket in data.values():
        bucket["available"] = (
            bucket["received"] - bucket["reserved"] - bucket["consumed"]
        )
    return data


def release_reservations(user, o):
    active = list(
        scope(o.company, "stockreservation").filter(
            order=o, released=False, consumed=False
        )
    )
    for item in active:
        item.released = True
        item.revision += 1
        item.updated_by = user
        item.save()
    if active:
        log(user, o, "stock released", {"count": len(active)})
    return len(active)


def consume_reservations(user, o):
    active = list(
        scope(o.company, "stockreservation").filter(
            order=o, released=False, consumed=False
        )
    )
    for item in active:
        item.consumed = True
        item.revision += 1
        item.updated_by = user
        item.save()
    if active:
        log(user, o, "stock consumed", {"count": len(active)})
    return len(active)


def reserve_stock(user, o, release=False):
    """Reserve available received stock for a confirmed, synced order under tenant lock."""
    c = o.company
    if release:
        require(o.status != "Completed", "Completed order stock is already consumed")
        return {"released": release_reservations(user, o)}
    require(
        o.synced and o.status in M.STATES[3:7],
        "Confirm and synchronize the order before reserving stock",
    )
    needed_rows = [
        r
        for r in children(o, "requirement").select_related("material", "meal")
        if r.material_id and r.quantity > 0
    ]
    require(needed_rows, "No material requirements to reserve")
    # Release existing active reservations for this order so re-reservation is idempotent
    release_reservations(user, o)
    balances = material_stock(c, {r.material_id for r in needed_rows})
    needed_by_mat = defaultdict(D)
    for r in needed_rows:
        needed_by_mat[r.material_id] += r.quantity
    for mid, total_qty in needed_by_mat.items():
        avail = balances[mid]["available"]
        if total_qty > avail:
            mat = M.Material.objects.get(pk=mid)
            require(
                False,
                f"Insufficient available stock for {mat.name}: need {total_qty}, available {avail}",
            )
    created = []
    for r in needed_rows:
        obj = M.StockReservation.objects.create(
            company=c,
            order=o,
            meal=r.meal,
            requirement=r,
            material=r.material,
            quantity=r.quantity,
            created_by=user,
            updated_by=user,
        )
        created.append(row(obj))
    log(user, o, "stock reserved", {"count": len(created)})
    return {"reserved": len(created), "items": plain(created)}


def version_template(user, template, reason=""):
    last = (
        scope(user.company, "templateversion")
        .filter(template=template)
        .order_by("-version_number")
        .first()
    )
    num = (last.version_number + 1) if last else 1
    return M.TemplateVersion.objects.create(
        company=user.company,
        template=template,
        version_number=num,
        name=template.name,
        hindi=template.hindi,
        gujarati=template.gujarati,
        body=template.body,
        body_hi=template.body_hi,
        body_gu=template.body_gu,
        default=template.default,
        reason=reason,
        created_by=user,
        updated_by=user,
    )


def rollback_template(user, version, reason=""):
    from .catalog import clean_html

    t = version.template
    t.name = version.name
    t.hindi = version.hindi
    t.gujarati = version.gujarati
    t.body = clean_html(version.body)
    t.body_hi = clean_html(version.body_hi)
    t.body_gu = clean_html(version.body_gu)
    t.default = version.default
    t.revision += 1
    t.updated_by = user
    t.save()
    if t.default:
        scope(user.company, "template").filter(
            kind=t.kind, order=t.order, default=True
        ).exclude(pk=t.pk).update(default=False)
    note = reason.strip() or f"Rolled back to v{version.version_number}"
    snap = version_template(user, t, note)
    log(
        user,
        t,
        "rollback",
        {"restored_version": version.version_number, "new_version": snap.version_number, "reason": note},
    )
    return t


def stock_plan(o, group):
    """Compare requirements against stock available after other events' active reservations."""
    balances = material_stock(o.company)
    # Add back this order's own active reservations so it isn't double-subtracted
    for own in scope(o.company, "stockreservation").filter(
        order=o, released=False, consumed=False
    ):
        balances[own.material_id]["available"] += own.quantity
    available = {mid: max(D(0), b["available"]) for mid, b in balances.items()}
    groups = {}
    for r in children(o, "requirement").select_related(
        "selection__dish", "material", "meal__meal_type", "supplier", "godown", "agency"
    ):
        dimensions = {
            "Material": r.name,
            "Dish": r.selection.dish.name if r.selection else "General",
            "Meal": f"{r.meal.meal_type.name} · {r.meal.date} {r.meal.time:%H:%M}",
            "Category": r.category,
            "Supplier": r.supplier.name if r.supplier else "Unassigned",
            "Godown": r.godown.name if r.godown else "Unassigned",
            "Agency": r.agency.name if r.agency else "In-house",
            "Time": str(r.required_at or "Unscheduled"),
        }
        dim = dimensions[group]
        key = (dim, r.material_id, r.name, r.unit)
        line = groups.setdefault(
            key,
            dict(
                group=dim,
                name=r.name,
                unit=r.unit,
                required=D(0),
                stock=D(0),
                reserved=balances[r.material_id]["reserved"] if r.material_id else D(0),
                purchase=D(0),
            ),
        )
        stock = min(r.quantity, available.get(r.material_id, D(0)))
        if r.material_id in available:
            available[r.material_id] -= stock
        line["required"] += r.quantity
        line["stock"] += stock
        line["purchase"] += r.quantity - stock
    return plain(sorted(groups.values(), key=lambda line: line["group"]))


def revise_ingredients(user, items, values):
    by_recipe = defaultdict(list)
    for obj in items:
        by_recipe[obj.recipe].append(obj.pk)
    for recipe, ids in by_recipe.items():
        target = save(user, "recipe", row(recipe))
        for line in scope(user.company, "ingredient").filter(recipe=recipe):
            save(
                user,
                "ingredient",
                {
                    **row(line),
                    **(values if line.pk in ids else {}),
                    "recipe": target.pk,
                },
            )


def add_sides(user, selection):
    added = []
    for dish in selection.dish.served_with.filter(
        company=user.company, archived=False, active=True
    ):
        if (
            not scope(user.company, "selection")
            .filter(dish=dish, meal=selection.meal)
            .exists()
        ):
            added.append(row(select(user, selection.meal, dish)))
    return added
