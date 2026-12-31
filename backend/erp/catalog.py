"""The client form contract is generated from the same allowlist used for writes."""

from datetime import datetime, time, timedelta

import base64
import io

import nh3
from django.core.exceptions import ValidationError as DjangoError
from django.db import models as m
from PIL import Image
from rest_framework import serializers as s
from rest_framework.exceptions import NotFound

from . import models as M
from .engine import conversion
from .security import gate, log, password, require

from django.apps import apps

MODELS = {
    x._meta.model_name: x
    for x in apps.get_app_config("erp").get_models()
    if issubclass(x, M.Record)
}
MODELS.update(account=M.Account, role=M.Role, audit=M.Audit)
READ = {
    "audit",
    "movement",
    "document",
    "payment",
    "menuversion",
    "costsnapshot",
    "invoiceitem",
    "stockreservation",
    "templateversion",
}
PRIVATE = {
    "account": "handle first_name last_name email role is_active",
    "role": "name rights reports",
    "audit": "timestamp resource object_id action actor details",
}
HIDDEN = "id company archived created_by updated_by created_at updated_at revision synced final totals snapshot token opened approved calculated reason inquiry".split()
LOCKED = {
    "order": ["status"],
    "purchase": ["status"],
    "requirement": ["agency"],
    "link": [],
}


def scope(c, key, active=False):
    if key not in MODELS:
        raise NotFound()
    q = MODELS[key].objects.filter(company=c)
    if key not in PRIVATE:
        q = q.filter(archived=False)
        if active:
            q = q.filter(active=True)
    return q.order_by("-pk")


def get(c, key, pk):
    try:
        return scope(c, key).get(pk=int(pk))
    except (TypeError, ValueError, MODELS[key].DoesNotExist):
        raise NotFound()


def fields(key):
    if key in PRIVATE:
        return PRIVATE[key].split()
    model = MODELS[key]
    keys = [
        f.name
        for f in (*model._meta.fields, *model._meta.many_to_many)
        if f.name not in HIDDEN + LOCKED.get(key, [])
    ]
    if key == "followup":
        keys.insert(0, "inquiry")
    if "active" in keys:
        keys.remove("active")
        keys.append("active")
    return keys


def schema(key):
    result = []
    for name in fields(key):
        f = MODELS[key]._meta.get_field(name)
        d = dict(
            name=name,
            type=f.get_internal_type(),
            required=not (f.blank or f.has_default()),
            default=f.get_default() if f.has_default() else None,
        )
        if f.choices:
            d["choices"] = [v for v, _ in f.choices if v != "Converted"]
        if f.is_relation:
            d["ref"] = f.related_model._meta.model_name
        result.append(d)
    if key == "account":
        result.append(dict(name="password", type="password"))
    return result


def row(obj):
    k = obj._meta.model_name
    keys = fields(k) + ([] if k in PRIVATE else ["created_at", "revision"])
    keys += dict(
        menuversion=["snapshot"],
        costsnapshot=["final", "totals"],
        order=["status", "synced", "inquiry"],
        purchase=["status", "totals"],
        link=["token", "opened"],
        requirement=["agency", "reason", "approved", "calculated"],
        role=["administrator"],
        staffing=["approved"],
    ).get(k, [])
    out = {"id": obj.pk}
    for n in keys:
        f = obj._meta.get_field(n)
        out[n] = (
            [x.pk for x in getattr(obj, n).all()]
            if f.many_to_many
            else getattr(obj, f.attname)
        )
    return out


def image(data):
    if not data:
        return ""
    try:
        raw = base64.b64decode(data.split(",")[1], validate=True)
        if len(raw) >= 1500000:
            raise ValueError()
        im = Image.open(io.BytesIO(raw), formats=["PNG", "JPEG", "WEBP"])
        if im.width * im.height > 10000000:
            raise ValueError()
        im.thumbnail((1000, 1000))
        file = io.BytesIO()
        im.convert("RGB").save(file, format="JPEG", quality=85)
        return "data:image/jpeg;base64," + base64.b64encode(file.getvalue()).decode()
    except Exception:
        raise s.ValidationError(
            "Use a JPEG, PNG or WebP under 1.5 MB and 10 megapixels"
        )


def clean_html(value):
    return nh3.clean(
        value,
        tags=set(
            "p br b i u strong em h2 h3 ul ol li table thead tbody tr td th div".split()
        ),
        attributes={},
    )


def parse(c, key, data, obj=None):
    names = fields(key)
    Meta = type("Meta", (), dict(model=MODELS[key], fields=names, validators=[]))
    Serializer = type(key + "Serializer", (s.ModelSerializer,), {"Meta": Meta})
    ser = Serializer(
        obj, data={k: v for k, v in data.items() if k in names}, partial=bool(obj)
    )
    for field in ser.fields.values():
        rel = getattr(field, "child_relation", field)
        if getattr(rel, "queryset", None) is not None:
            rel.queryset = scope(c, rel.queryset.model._meta.model_name)
    ser.is_valid(raise_exception=True)
    vals = dict(ser.validated_data)
    if "image" in vals:
        vals["image"] = image(vals["image"])
    if key == "template":
        for n in ["body", "body_hi", "body_gu"]:
            if n in vals:
                vals[n] = clean_html(vals[n])
    return vals


def shift_window(day, shift):
    start = datetime.combine(day, shift.start_time if shift else time.min)
    end = datetime.combine(day, shift.end_time if shift else time.min)
    return start, end if end > start else end + timedelta(days=1)


def check_staff(q, day, shift, people):
    start, end = shift_window(day, shift)
    delta = timedelta(days=1)
    for person in people:
        jobs = (
            q.filter(
                people=person,
                meal__date__range=(day - delta, day + delta),
                active=True,
                meal__active=True,
                meal__order__active=True,
            )
            .exclude(meal__order__status="Cancelled")
            .select_related("meal", "shift")
        )
        for job in jobs:
            a, b = shift_window(job.meal.date, job.shift)
            require(end <= a or start >= b, f"{person.name} already assigned")


def validate(obj, c, k, links):
    q = scope(c, k).exclude(pk=obj.pk)
    if k == "contact":
        require(not q.filter(mobile=obj.mobile).exists(), "Mobile already registered")
    if k == "unit":
        if obj.pk and M.Unit.objects.filter(parent=obj).exists():
            old = M.Unit.objects.get(pk=obj.pk)
            require(
                (old.parent_id, old.equivalent) == (obj.parent_id, obj.equivalent),
                "A parent conversion is already in use",
            )
        ancestor = obj.parent
        while ancestor:
            require(ancestor.pk != obj.pk, "Circular unit hierarchy")
            ancestor = ancestor.parent
        conversion(obj, obj)
        if obj.pk and M.Material.objects.filter(unit=obj).exists():
            old = M.Unit.objects.get(pk=obj.pk)
            require(
                (old.parent_id, old.equivalent) == (obj.parent_id, obj.equivalent),
                "Create a new unit for a different conversion",
            )
    if k == "dish":
        if obj.subcategory:
            require(
                obj.subcategory.category_id == obj.category_id,
                "Subcategory belongs to another category",
            )
        stack = list(links.get("served_with", []))
        visited = set()
        while stack:
            d = stack.pop()
            require(d.pk != obj.pk, "Circular served-with dishes")
            if d.pk not in visited:
                stack.extend(d.served_with.all())
                visited.add(d.pk)
    if hasattr(obj, "from_guests"):
        require(obj.from_guests <= obj.to_guests, "Invalid guest range")
        for n in ["dish", "material", "recipe", "kind", "agency", "shift"]:
            if hasattr(obj, n):
                q = q.filter(**{n: getattr(obj, n)})
        if obj.active:
            if isinstance(obj, M.Range) and obj.default:
                require(
                    not q.filter(active=True, default=True).exists(),
                    "Only one active default per group",
                )
            require(
                not q.filter(
                    active=True,
                    from_guests__lte=obj.to_guests,
                    to_guests__gte=obj.from_guests,
                ).exists(),
                "Overlapping active guest ranges",
            )
    if k == "ingredient":
        require(
            not scope(c, "selection").filter(recipe=obj.recipe).exists(),
            "Copy the assigned recipe before adding ingredients",
        )
        conversion(obj.unit, obj.material.unit)
    if k == "material" and obj.pk:
        original = M.Material.objects.get(pk=obj.pk)
        if original.unit_id != obj.unit_id:
            require(
                not M.Ingredient.objects.filter(material=obj).exists()
                and not M.PurchaseLine.objects.filter(material=obj).exists(),
                "A used material must retain its pricing unit",
            )
    if k == "packageitem":
        for dish in links.get("selected", []) + links.get("optional", []):
            require(
                dish.category == obj.category
                and (not obj.package.vegetarian or dish.food != "Non-vegetarian"),
                "Invalid dish for this package",
            )
        require(len(links.get("selected", [])) <= obj.limit, "Package limit exceeded")
        require(
            not q.filter(package=obj.package, category=obj.category).exists(),
            "Category already configured",
        )
    if k == "link":
        require(
            (obj.channel == "Menu") == bool(obj.order),
            "Menu links require an order. Inquiry links must leave the order empty.",
        )
        require(
            obj.expires > M.timezone.now() or not obj.active,
            "Expiry must be in the future",
        )
    if k == "inquiry":
        require(
            obj.status != "Converted", "Use the booking action to convert an inquiry"
        )
    if k == "order":
        require(obj.end >= obj.start, "End must be on or after start")
        if obj.pk:
            meals = scope(c, "meal", True).filter(order=obj)
            require(
                not meals.exclude(date__range=(obj.start, obj.end)).exists(),
                "Existing meals must fit the event dates",
            )
            from .operations import sale

            sale(obj, meals)
    if k == "meal":
        require(obj.order.start <= obj.date <= obj.order.end, "Meal date outside event")
        if obj.pk and scope(c, "selection").filter(meal=obj).exists():
            require(
                M.Meal.objects.get(pk=obj.pk).package_id == obj.package_id,
                "Remove existing dishes before switching package",
            )
    if k == "selection":
        if (
            obj.pk
            and scope(c, "requirement").filter(selection=obj, approved=True).exists()
        ):
            old = M.Selection.objects.get(pk=obj.pk)
            require(
                old.dish_id == obj.dish_id and old.mode == obj.mode,
                "Release approved overrides first",
            )
        if not obj.recipe and obj.mode == "In-house":
            obj.recipe = scope(c, "recipe", True).filter(dish=obj.dish).first()
        if obj.recipe:
            require(obj.dish == obj.recipe.dish, "Recipe belongs to another dish")
        if obj.mode == "Outsourced":
            require(
                obj.agency and obj.dish.outsource, "Choose an eligible dish and agency"
            )
        pack = obj.meal.package
        if pack:
            rule = (
                scope(c, "packageitem", True)
                .filter(package=pack, category=obj.dish.category)
                .first()
            )
            require(
                rule
                and (
                    rule.selected.filter(pk=obj.dish_id).exists()
                    or rule.optional.filter(pk=obj.dish_id).exists()
                ),
                "Dish outside package",
            )
            require(
                q.filter(meal=obj.meal, dish__category=obj.dish.category).count()
                < rule.limit,
                "Package limit reached",
            )
    if k == "staffing" and obj.active:
        people = links.get("people")
        if people is None:
            people = obj.people.all() if obj.pk else []
        check_staff(q, obj.meal.date, obj.shift, people)
    if obj.pk and k in ("meal", "shift"):
        assignments = (
            scope(c, "staffing", True)
            .filter(**{k: obj})
            .select_related("meal", "shift")
        )
        for job in assignments:
            check_staff(
                scope(c, "staffing").exclude(pk=job.pk),
                obj.date if k == "meal" else job.meal.date,
                obj if k == "shift" else job.shift,
                job.people.all(),
            )
    if k in ["layout", "template"] and obj.default:
        if k == "template":
            q = q.filter(order=obj.order)
        q.filter(kind=obj.kind, default=True).update(default=False)


def editable(obj):
    k = obj._meta.model_name
    order = (
        obj
        if k == "order"
        else obj.order
        if k == "meal"
        else obj.meal.order
        if k in ("staffing", "selection", "requirement")
        else None
    )
    if order and order.pk:
        require(
            order.status not in ["Completed", "Cancelled"]
            and not scope(obj.company, "document")
            .filter(order=order, kind="Invoice")
            .exists(),
            "Order is locked",
        )
        return order
    if k in ["purchase", "purchaseline"]:
        require(
            (obj if k == "purchase" else obj.purchase).status == "Pending",
            "Purchase already approved",
        )
    if k == "inquiry":
        require(obj.status != "Converted", "Converted inquiry is locked")


def save(user, k, data, obj=None, internal=False):
    c = user.company
    if not internal:
        gate(user, k, "edit" if obj else "create")
    require(k not in READ, "Immutable record")
    if k in ("role", "account"):
        require(user.role.administrator, "Administrator required")
    if obj:
        editable(obj)
        if hasattr(obj, "revision"):
            require(
                data.get("revision") == obj.revision,
                "Record changed. Refresh and retry.",
            )
        if k == "role":
            require(not obj.administrator, "Administrator role is protected")
        if k in ["recipe", "ingredient", "supplierrate"]:
            raise s.ValidationError("Create a new version instead")
        if k == "requirement":
            raise s.ValidationError("Use a reasoned adjustment")
    vals = parse(c, k, data, obj)
    instance = obj or MODELS[k](company=c)
    links = {}
    for n, v in vals.items():
        field = instance._meta.get_field(n)
        if field.many_to_many:
            links[n] = v
        else:
            if obj and k == "template" and n == "kind":
                require(obj.kind == v, "Cannot change template group")
            if (
                obj
                and n in ("order", "meal", "purchase", "inquiry")
                and field.is_relation
            ):
                require(getattr(obj, n) == v, "Parent cannot change")
            setattr(instance, n, v)
    if k == "account":
        if obj and not instance.is_active:
            instance.epoch += 1
        instance.handle = instance.handle.lower()
        if obj and (not instance.is_active or not instance.role.administrator):
            require(
                scope(c, k)
                .exclude(pk=obj.pk)
                .filter(role__administrator=True, is_active=True)
                .exists(),
                "Keep an active administrator",
            )
        require(obj or data.get("password"), "Enter a password")
        if data.get("password"):
            password(instance, data["password"])
    elif k == "role":
        for rights in [instance.rights, instance.reports]:
            require(
                isinstance(rights, dict)
                and all(isinstance(v, list) for v in rights.values()),
                "Invalid rights",
            )
    else:
        if obj:
            instance.revision += 1
        else:
            instance.created_by = user
        instance.updated_by = user
    order = editable(instance)
    if order and k in ("order", "meal", "selection"):
        if k == "order":
            instance.synced = False
        else:
            M.Order.objects.filter(pk=order.pk).update(
                synced=False, revision=m.F("revision") + 1
            )
    if k == "staffing":
        instance.approved = False
    if k == "requirement":
        require(instance.selection is None, "Manual items must have no menu selection")
        require(instance.material, "Material is required")
        instance.unit = instance.material.unit.symbol
        instance.name = instance.material.name
        instance.category = "Additional"
        require(instance.quantity > 0, "Positive quantity required")
    validate(instance, c, k, links)
    try:
        instance.full_clean(exclude=["password"] if k == "account" else [])
    except DjangoError as e:
        raise s.ValidationError(e.message_dict)
    instance.save()
    for n, v in links.items():
        getattr(instance, n).set(v)
    if k == "selection":
        from .operations import version_menu

        version_menu(user, instance.meal)
    if k == "template":
        from .operations import version_template

        version_template(user, instance, "Edit" if obj else "Initial version")
    if k == "meal" and obj:
        from .operations import sale

        sale(order, scope(c, "meal", True).filter(order=order))
    log(
        user,
        instance,
        "edit" if obj else "create",
        {
            n: v
            for n, v in row(instance).items()
            if n not in ("image", "token") and (n in data or n == "revision")
        }
        if k != "account"
        else {"handle": instance.handle},
    )
    return instance
