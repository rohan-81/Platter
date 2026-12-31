from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError as DJError
from django.db import DataError, IntegrityError, transaction
from django.db.models import Q, Sum
from django.utils import timezone
from django_filters import FilterSet
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework.response import Response
from rest_framework.views import APIView


class CookieScheme(OpenApiAuthenticationExtension):
    target_class = "erp.authentication.SessionJWT"
    name = "sessionJWT"

    def get_security_definition(self, auto_schema):
        return {
            "type": "apiKey",
            "in": "cookie",
            "name": "access",
            "description": "Use POST /api/session/ and send the CSRF token on every unsafe request.",
        }


from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny

from . import models as M
from . import operations as ops
from .catalog import (
    MODELS,
    PRIVATE,
    READ,
    editable,
    fields,
    get,
    image,
    parse,
    row,
    save,
    schema,
    scope,
)
from .reports import REPORTS, download, import_sheet, report
from .security import LoginThrottle, allowed, gate, lock, log, password, require


class Base(APIView):
    serializer_class = OpenApiTypes.OBJECT

    def initial(self, r, *args, **kwargs):
        super().initial(r, *args, **kwargs)
        if r.method in ["POST", "PATCH"]:
            require(isinstance(r.data, dict), "Expected an object")

    def handle_exception(self, e):
        from zipfile import BadZipFile
        from openpyxl.utils.exceptions import InvalidFileException

        if isinstance(e, (BadZipFile, InvalidFileException)):
            return Response({"error": "Invalid workbook"}, 400)
        if isinstance(
            e,
            (
                DJError,
                ValueError,
                InvalidOperation,
                DataError,
                IntegrityError,
                TypeError,
                KeyError,
                OverflowError,
            ),
        ):
            msg = (
                "Duplicate or invalid value"
                if not isinstance(e, (DJError, ValueError))
                else str(e)
            )
            return Response({"error": msg}, 400)
        return super().handle_exception(e)


class Meta(Base):
    def get(self, r):
        u = r.user
        c = u.company
        return Response(
            dict(
                company=dict(
                    name=c.name,
                    address=c.address,
                    gstin=c.gstin,
                    logo=c.logo,
                    code=c.code,
                ),
                profile=dict(
                    handle=u.handle,
                    first_name=u.first_name,
                    last_name=u.last_name,
                    email=u.email,
                ),
                role=u.role.name,
                admin=u.role.administrator,
                platform_admin=u.platform_admin,
                rights=u.role.rights,
                reports=u.role.reports,
                states=M.STATES,
                reportNames=list(REPORTS),
                models={k: schema(k) for k in MODELS if allowed(u, k)},
                readonly=list(READ),
            )
        )

    @transaction.atomic
    def post(self, r):
        u = r.user
        c = lock(u.company)
        d = r.data
        if d.get("company"):
            require(u.role.administrator, "Administrator required")
            c.name = d["name"]
            c.address = d.get("address", "")
            c.gstin = d.get("gstin", "")
            c.logo = image(d.get("logo"))
            c.full_clean()
            c.save()
        else:
            if d.get("password") or d.get("email") != u.email:
                require(
                    u.check_password(d.get("current", "")), "Incorrect current password"
                )
            u.first_name = d.get("first_name", "")
            u.last_name = d.get("last_name", "")
            u.email = d.get("email", "")
            u.full_clean()
            if d.get("password"):
                password(u, d["password"])
            else:
                u.save()
        log(u, u, "profile changed")
        return Response({"ok": True})


def filtered(r, k):
    q = scope(r.user.company, k)
    params = r.query_params
    names = {
        f.name: f
        for f in MODELS[k]._meta.fields
        if f.name in fields(k) + ["id", "status", "inquiry", "agency"]
        and not isinstance(f, M.m.JSONField)
    }
    exact = [n for n in names if n in params and params[n] and not names[n].is_relation]
    if exact:
        Meta = type("Meta", (), dict(model=MODELS[k], fields=exact))
        filters = type("Filters", (FilterSet,), {"Meta": Meta})(params, queryset=q)
        require(filters.is_valid(), "Invalid filter")
        q = filters.qs
    for n, f in names.items():
        if f.is_relation and params.get(n):
            q = q.filter(**{n + "_id": int(params[n])})
    if k in ["selection", "requirement", "staffing"] and params.get("order"):
        q = q.filter(meal__order_id=int(params["order"]))
    if k == "selection":
        for name, field in [
            ("category", "dish__category"),
            ("food", "dish__food"),
            ("subcategory", "dish__subcategory"),
        ]:
            if params.get(name):
                q = q.filter(**{field: params[name]})
    if params.get("search"):
        cond = Q(pk=int(params["search"])) if params["search"].isdigit() else Q(pk=None)
        for n, f in names.items():
            if isinstance(f, (M.m.CharField, M.m.TextField)) and n != "image":
                cond |= Q(**{n + "__icontains": params["search"]})
        q = q.filter(cond)
    by = params.get("sort", "-id")
    if by.lstrip("-") in names:
        q = q.order_by(by)
    return q


def expanded(obj, stock_map=None):
    d = row(obj)
    if isinstance(obj, M.Document):
        d.update(ops.balance(obj), total=obj.snapshot["total"])
    if isinstance(obj, M.Package):
        d["total_items"] = sum(
            x.limit for x in scope(obj.company, "packageitem", True).filter(package=obj)
        )
    if isinstance(obj, M.Ingredient):
        i = obj
        d["cost"] = ops.E.rounded(
            ops.E.requirement(
                i.quantity,
                i.recipe.base_guests,
                i.recipe.base_guests,
                i.recipe.yield_percent,
                i.recipe.waste_percent,
                ops.E.conversion(i.unit, i.material.unit),
                i.fixed or i.material.fixed,
            )
            * (i.rate if i.rate is not None else i.material.rate)
        )
    if isinstance(obj, M.Material):
        if stock_map is not None:
            bucket = stock_map.get(obj.pk)
        else:
            bucket = ops.material_stock(obj.company, [obj.pk]).get(obj.pk)
        if bucket:
            d["stock"] = bucket["available"]
            d["received_stock"] = bucket["received"]
            d["reserved_stock"] = bucket["reserved"]
            d["consumed_stock"] = bucket["consumed"]
        else:
            d["stock"] = 0
            d["received_stock"] = 0
            d["reserved_stock"] = 0
            d["consumed_stock"] = 0
    if isinstance(obj, M.PurchaseLine):
        d["total"] = ops.E.rounded(obj.quantity * obj.rate)
    if isinstance(obj, M.Recipe):
        total = Decimal(0)
        for i in scope(obj.company, "ingredient", True).filter(
            recipe=obj, from_guests__lte=obj.base_guests, to_guests__gte=obj.base_guests
        ):
            total += ops.E.rounded(
                ops.E.requirement(
                    i.quantity,
                    obj.base_guests,
                    obj.base_guests,
                    obj.yield_percent,
                    obj.waste_percent,
                    ops.E.conversion(i.unit, i.material.unit),
                    i.fixed or i.material.fixed,
                )
                * (i.rate if i.rate is not None else i.material.rate)
            )
        d["cost"] = total
    return d


def stock_totals(company, items):
    ids = [x.pk for x in items if isinstance(x, M.Material)]
    if not ids:
        return None
    return ops.material_stock(company, ids)


class Records(Base):
    def get(self, r, key, pk=None):
        gate(r.user, key)
        if pk:
            return Response(expanded(get(r.user.company, key, pk)))
        q = filtered(r, key)
        if r.GET.get("file"):
            gate(r.user, key, "export" if r.GET["file"] == "xlsx" else "print")
            items = list(q)
            smap = stock_totals(r.user.company, items) if key == "material" else None
            return download(r, key.title(), [expanded(x, smap) for x in items], key)
        limit = max(1, min(500, int(r.GET.get("limit", 25))))
        start = max(0, int(r.GET.get("offset", 0)))
        items = list(q[start : start + limit])
        smap = stock_totals(r.user.company, items) if key == "material" else None
        return Response(
            {
                "count": q.count(),
                "results": [expanded(x, smap) for x in items],
            }
        )

    @transaction.atomic
    def post(self, r, key, pk=None):
        lock(r.user.company)
        require(not pk, "Use PATCH")
        require(key != "order", "Use the booking wizard")
        if r.FILES.get("file"):
            gate(r.user, key, "create")
            return Response(import_sheet(r, key))
        return Response(row(save(r.user, key, r.data)), 201)

    @transaction.atomic
    def patch(self, r, key, pk):
        lock(r.user.company)
        gate(r.user, key, "edit")
        return Response(row(save(r.user, key, r.data, get(r.user.company, key, pk))))

    @transaction.atomic
    def delete(self, r, key, pk):
        lock(r.user.company)
        gate(r.user, key, "delete")
        require(
            key
            not in READ
            | set(PRIVATE)
            | {"recipe", "ingredient", "supplierrate", "order", "requirement"},
            "Protected history",
        )
        obj = get(r.user.company, key, pk)
        o = editable(obj)
        if o:
            if key == "selection":
                require(
                    not scope(o.company, "requirement")
                    .filter(selection=obj, approved=True)
                    .exists(),
                    "Release approved overrides first",
                )
            if key == "meal":
                require(
                    not scope(o.company, "selection").filter(meal=obj).exists()
                    and not scope(o.company, "staffing").filter(meal=obj).exists(),
                    "Remove assignments and selections first",
                )
            if key == "meal":
                require(
                    scope(o.company, "meal").filter(order=o).count() > 1,
                    "Keep at least one meal",
                )
            o.synced = False
            o.save()
        obj.archived = True
        if hasattr(obj, "revision"):
            obj.revision += 1
        if hasattr(obj, "updated_by"):
            obj.updated_by = r.user
        obj.save()
        if key == "selection":
            ops.version_menu(r.user, obj.meal)
        if key == "meal":
            ops.sale(o, ops.children(o, "meal"))
        log(r.user, obj, "archive")
        return Response({"ok": True})


@extend_schema_view(
    get=extend_schema(
        operation_id="records_list",
        description="Company-scoped collection. Use search, sort, limit, offset and exact model field filters. See GET /api/meta/ for the field contract.",
    )
)
class Collection(Records):
    http_method_names = ["get", "post", "head", "options"]


class Detail(Records):
    http_method_names = ["get", "patch", "delete", "head", "options"]


class Actions(Base):
    """Transactional actions: book, preview, bulk, copy-recipe, approve, receive, staff, adjust, pay, transition, sync, cost, issue, rules. See docs/API.md."""

    @transaction.atomic
    def post(self, r, op):
        u = r.user
        c = lock(u.company)
        d = r.data
        pk = d.get("id")
        if op == "book":
            gate(u, "order", "create")
            return Response(row(ops.booking(u, d)), 201)
        if op == "preview":
            gate(u, "order", "create")
            meals = d.get("meals", [])

            def tax(item):
                tid = item.get("tax") or d.get("tax")
                return ops.rate(
                    get(c, "tax", tid) if tid else None,
                    d.get("interstate"),
                    M.timezone.localdate()
                    if not item.get("date")
                    else M.m.DateField().to_python(item["date"]),
                )

            lines = [
                (Decimal(str(x.get("price") or 0)) * int(x.get("guests") or 0), tax(x))
                for x in meals
            ]
            extras = Decimal(str(d.get("extras") or 0))
            if extras:
                lines.append((extras, tax({"date": d.get("start")})))
            return Response(
                ops.plain(ops.E.bill(lines, Decimal(str(d.get("discount") or 0))))
            )
        if op == "bulk":
            require(isinstance(d.get("apply", False), bool), "Apply must be boolean")
            require(
                isinstance(d.get("items"), list) and 0 < len(d["items"]) <= 500,
                "Select up to 500 records",
            )
            k = d["key"]
            if k == "supplierrate":
                gate(u, "material")
                gate(u, k)
                gate(u, k, "create")
                values = d["values"]
                require(
                    set(values) == {"rate", "supplier", "effective"},
                    "Enter supplier, effective date and rate",
                )
                seen = set()
                planned = []
                changes = []
                for item in d["items"]:
                    mat = get(c, "material", item["id"])
                    require(mat.pk not in seen, "Material selected more than once")
                    seen.add(mat.pk)
                    require(item["revision"] == mat.revision, "Refresh before applying")
                    data = dict(values, material=mat.pk)
                    parsed = parse(c, k, data)
                    existing = (
                        scope(c, k, True)
                        .filter(
                            material=mat,
                            supplier=parsed["supplier"],
                            effective__lte=parsed["effective"],
                        )
                        .order_by("-effective", "-pk")
                        .first()
                    )
                    planned.append(data)
                    changes.append(
                        dict(
                            id=mat.pk,
                            before={
                                "rate": str(existing.rate) if existing else None,
                                "version": existing.pk if existing else None,
                            },
                            after=values,
                        )
                    )
                if d.get("apply"):
                    require(
                        changes == d.get("preview"),
                        "Supplier rates changed. Preview again before applying.",
                    )
                    for data in planned:
                        save(u, k, data)
                return Response(changes)
            gate(u, k, "edit")
            allowed_bulk = {
                "material": {"unit", "category", "default_supplier", "rate", "fixed"},
                "dish": {"category", "subcategory", "chef", "price"},
                "ingredient": {"material", "unit", "rate"},
                "agencyrule": {"agency", "unit", "rate", "quantity"},
            }
            require(k in allowed_bulk, "Unsupported operation")
            require(
                isinstance(d.get("values"), dict) and bool(d["values"]),
                "Select fields to update",
            )
            require(set(d["values"]) <= allowed_bulk[k], "Unsupported field")
            changes = []
            ingredients = []
            for item in d["items"]:
                obj = get(c, k, item["id"])
                require(item["revision"] == obj.revision, "Refresh before applying")
                patch = dict(d["values"])
                if (
                    k == "dish"
                    and "category" in patch
                    and "subcategory" not in patch
                    and obj.subcategory_id
                    and str(obj.subcategory.category_id) != str(patch["category"])
                ):
                    patch["subcategory"] = None
                parse(c, k, patch, obj)
                changes.append(
                    dict(
                        id=obj.pk,
                        before={n: row(obj)[n] for n in patch},
                        after=patch,
                    )
                )
                if d.get("apply"):
                    if k == "ingredient":
                        gate(u, "recipe", "create")
                        ingredients.append(obj)
                    else:
                        save(u, k, dict(patch, revision=obj.revision), obj)
            if ingredients:
                ops.revise_ingredients(u, ingredients, d["values"])
            return Response(changes)
        if op == "sides":
            gate(u, "selection")
            return Response(ops.add_sides(u, get(c, "selection", pk)))
        if op == "copy-recipe":
            gate(u, "recipe")
            gate(u, "ingredient")
            src = get(c, "recipe", pk)
            version = save(u, "recipe", dict(row(src), dish=d["dish"]))
            for line in scope(c, "ingredient").filter(recipe=src):
                save(u, "ingredient", dict(row(line), recipe=version.pk))
            return Response(row(version))
        if op in ("approve", "receive"):
            gate(u, "purchase", "approve")
            p = get(c, "purchase", pk)
            ops.procurement(u, p, op)
            return Response(row(p))
        if op == "staff":
            gate(u, "staffing", "approve")
            obj = get(c, "staffing", pk)
            editable(obj)
            obj.approved = True
            obj.revision += 1
            obj.updated_by = u
            obj.save()
            log(u, obj, "approved")
            return Response(row(obj))
        if op == "adjust":
            gate(u, "requirement", "approve")
            obj = get(c, "requirement", pk)
            editable(obj)
            require(d.get("reason", "").strip(), "Enter a reason")
            require(
                d.get("revision", obj.revision) == obj.revision,
                "Requirement changed. Refresh and retry.",
            )
            previous_supplier = obj.supplier_id
            if d.get("release"):
                obj.quantity = obj.calculated
                obj.approved = False
            else:
                require(
                    "quantity" in d and d["quantity"] is not None,
                    "Enter a quantity",
                )
                obj.quantity = Decimal(str(d["quantity"]))
                obj.approved = True
            obj.reason = d["reason"]
            for n in ["supplier", "godown"]:
                if n in d:
                    setattr(
                        obj,
                        n,
                        get(c, "contact" if n == "supplier" else n, d[n])
                        if d[n]
                        else None,
                    )
            if "required_at" in d:
                obj.required_at = parse(
                    c, "requirement", {"required_at": d["required_at"]}, obj
                )["required_at"]
            obj.revision += 1
            obj.updated_by = u
            obj.full_clean()
            obj.save()
            if (
                obj.selection_id
                and obj.material_id
                and (previous_supplier != obj.supplier_id or d.get("release"))
            ):
                M.Order.objects.filter(pk=obj.meal.order_id).update(synced=False)
            log(u, obj, "adjusted", ops.plain(row(obj)))
            return Response(row(obj))
        if op == "rollback-template":
            gate(u, "template", "edit")
            gate(u, "template", "approve")
            ver = get(c, "templateversion", pk)
            return Response(row(ops.rollback_template(u, ver, d.get("reason", ""))))
        if op == "pay":
            if d.get("kind") in ("Refund", "Cancellation credit"):
                gate(u, "payment", "approve")
            gate(u, "payment", "create")
            return Response(row(ops.payment(u, get(c, "document", pk), d)))
        gate(u, "order")
        o = get(c, "order", pk)
        if op == "transition":
            gate(u, "order", "approve")
            ops.transition(u, o, d["status"], d.get("reason", ""))
            return Response(row(o))
        if op == "price":
            gate(u, "dish")
            meal = get(c, "meal", d["meal"])
            dish = get(c, "dish", d["dish"])
            require(meal.order_id == o.pk, "Invalid meal")
            rules = ops.E.matching(
                meal.guests, scope(c, "price", True).filter(dish=dish)
            )
            rule = rules[0] if rules else None
            return Response(dict(rate=rule.price if rule else dish.price))
        if op == "sync":
            gate(u, "requirement", "edit")
            require(isinstance(d.get("apply", False), bool), "Apply must be boolean")
            if d.get("apply") and "preview" in d:
                require(
                    d["preview"] == ops.sync(u, o, False),
                    "Requirements changed. Preview again before applying.",
                )
            return Response(ops.sync(u, o, d.get("apply", False)))
        if op == "stock":
            gate(u, "requirement")
            return Response(ops.stock_plan(o, d.get("group", "Material")))
        if op == "reserve":
            gate(u, "requirement", "approve")
            return Response(ops.reserve_stock(u, o, bool(d.get("release", False))))
        if op == "cost":
            gate(u, "cost")
            return Response(dict(final=bool(o.final), **ops.estimate(o)))
        if op == "issue":
            gate(u, "document", "create")
            return Response(row(ops.issue(u, o, d["kind"])))
        if op == "rules":
            gate(u, "staffing", "create")
            created = []
            for meal in ops.children(o, "meal"):
                for rule in ops.E.matching(
                    meal.guests, scope(c, "labourrule", True), "kind", "shift_id"
                ):
                    if (
                        not scope(c, "staffing")
                        .filter(meal=meal, kind=rule.kind, shift=rule.shift)
                        .exists()
                    ):
                        created.append(
                            row(
                                save(
                                    u,
                                    "staffing",
                                    dict(
                                        meal=meal.pk,
                                        kind=rule.kind,
                                        shift=rule.shift_id,
                                        rate=str(rule.rate),
                                        required=rule.required,
                                    ),
                                )
                            )
                        )
            return Response(created)
        raise NotFound()


class Dashboard(Base):
    def get(self, r):
        u = r.user
        c = u.company
        gate(u, "dashboard")
        events = []
        pending_menus = 0
        if allowed(u, "order"):
            from collections import defaultdict

            by_order = defaultdict(list)
            for meal in scope(c, "meal", True).select_related("tax"):
                by_order[meal.order_id].append(meal)
            selected_meals = set(
                scope(c, "selection", True).values_list("meal_id", flat=True)
            )
            for o in scope(c, "order", True).select_related("event_type", "tax"):
                meals = by_order[o.pk]
                needs_menu = (
                    o.status not in ("Completed", "Cancelled")
                    and any(m.pk not in selected_meals for m in meals)
                )
                if needs_menu:
                    pending_menus += 1
                totals = o.final or ops.sale(o, meals) if allowed(u, "cost") else {}
                events.append(
                    dict(
                        id=o.pk,
                        name=o.name,
                        event=o.event_type.name,
                        start=o.start,
                        end=o.end,
                        status=o.status,
                        venue=o.venue,
                        guests=sum(m.guests for m in meals),
                        time=min([m.time for m in meals], default=None),
                        revenue=totals.get("taxable"),
                        cost=o.final.get("cost") if allowed(u, "cost") else None,
                        needs_menu=needs_menu,
                    )
                )
        inquiries = (
            list(scope(c, "inquiry").values("date", "status"))
            if allowed(u, "inquiry")
            else []
        )
        return Response(
            dict(
                events=events,
                inquiries=inquiries,
                pending_menus=pending_menus,
                today=timezone.localdate(),
            )
        )


class Reports(Base):
    def get(self, r):
        return report(r)


class Platform(Base):
    """Platform-level super admin API. Never exposes private tenant business data."""

    def _require_platform_admin(self, user):
        require(user.platform_admin, "Platform administrator required")

    def get(self, r):
        if not r.user.platform_admin:
            return Response({"error": "Platform administrator required"}, 403)
        companies = []
        for comp in M.Company.objects.order_by("id"):
            qs = M.Account.objects.filter(company=comp)
            admins = list(
                qs.filter(role__administrator=True).values(
                    "id", "handle", "email", "is_active"
                )
            )
            companies.append(
                dict(
                    id=comp.pk,
                    code=comp.code,
                    name=comp.name,
                    active=comp.active,
                    address=comp.address,
                    gstin=comp.gstin,
                    user_count=qs.count(),
                    active_user_count=qs.filter(is_active=True).count(),
                    admins=admins,
                )
            )
        settings_map = {
            s.key: s.value for s in M.PlatformSetting.objects.order_by("key")
        }
        audits = list(
            M.PlatformAudit.objects.select_related("actor", "target_company")
            .order_by("-timestamp")[:100]
            .values(
                "id",
                "timestamp",
                "action",
                "actor__handle",
                "target_company__code",
                "details",
            )
        )
        return Response(
            dict(companies=companies, settings=settings_map, audit=audits)
        )

    @transaction.atomic
    def post(self, r):
        u = r.user
        if not u.platform_admin:
            return Response({"error": "Platform administrator required"}, 403)
        d = r.data
        op = d.get("action")
        if op == "create_company":
            code = str(d.get("code", "")).strip().upper()
            name = str(d.get("name", "")).strip()
            handle = str(d.get("handle", "")).strip().lower()
            email = str(d.get("email", "")).strip()
            pw = str(d.get("password", ""))
            require(code and name and handle and pw, "Enter code, name, admin username and password")
            comp = M.Company.objects.create(
                code=code,
                name=name,
                address=str(d.get("address", "")),
                gstin=str(d.get("gstin", "")),
            )
            role = M.Role.objects.create(
                company=comp, name="Company Admin", administrator=True
            )
            admin = M.Account(
                company=comp, role=role, handle=handle, email=email
            )
            password(admin, pw)
            M.PlatformAudit.objects.create(
                actor=u,
                action="create_company",
                target_company=comp,
                details={"code": code, "admin": handle},
            )
            return Response({"id": comp.pk, "code": comp.code}, 201)
        if op == "toggle_company":
            comp = M.Company.objects.select_for_update().filter(pk=d.get("id")).first()
            if not comp:
                raise NotFound()
            new_state = bool(d.get("active"))
            require(
                new_state or comp.pk != u.company_id,
                "Cannot deactivate your own active platform company",
            )
            comp.active = new_state
            comp.save(update_fields=["active"])
            if not new_state:
                M.Account.objects.filter(company=comp).update(
                    epoch=M.m.F("epoch") + 1
                )
            M.PlatformAudit.objects.create(
                actor=u,
                action="activate_company" if new_state else "deactivate_company",
                target_company=comp,
                details={"active": new_state},
            )
            return Response({"ok": True, "active": comp.active})
        if op == "create_admin":
            comp = M.Company.objects.select_for_update().filter(pk=d.get("company_id")).first()
            if not comp:
                raise NotFound()
            handle = str(d.get("handle", "")).strip().lower()
            email = str(d.get("email", "")).strip()
            pw = str(d.get("password", ""))
            require(handle and pw, "Enter admin username and password")
            role = M.Role.objects.filter(company=comp, administrator=True).first()
            if not role:
                role = M.Role.objects.create(
                    company=comp, name="Company Admin", administrator=True
                )
            acc = M.Account(company=comp, role=role, handle=handle, email=email)
            password(acc, pw)
            M.PlatformAudit.objects.create(
                actor=u,
                action="create_admin",
                target_company=comp,
                details={"handle": handle},
            )
            return Response({"id": acc.pk, "handle": acc.handle}, 201)
        if op == "update_settings":
            key = str(d.get("key", "")).strip()
            val = d.get("value")
            require(key and isinstance(val, dict), "Provide key and object value")
            obj, _ = M.PlatformSetting.objects.update_or_create(
                key=key, defaults={"value": val, "updated_by": u}
            )
            M.PlatformAudit.objects.create(
                actor=u,
                action="update_settings",
                details={"key": key, "value": val},
            )
            return Response({"key": obj.key, "value": obj.value})
        raise NotFound()


class IntakeThrottle(LoginThrottle):
    scope = "intake"


class Public(Base):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [IntakeThrottle]

    def link(self, token):
        obj = M.Link.objects.filter(
            active=True, archived=False, token=token, expires__gt=timezone.now()
        ).first()
        if not obj:
            raise NotFound()
        obj.opened = timezone.now()
        obj.save(update_fields=["opened"])
        return obj

    def get(self, r, token):
        link = self.link(token)
        if link.order:
            return Response(
                {
                    "menu": [
                        dict(
                            meal=m.meal_type.name,
                            date=m.date,
                            dishes=[
                                s.dish.name
                                for s in scope(link.company, "selection", True).filter(
                                    meal=m
                                )
                            ],
                        )
                        for m in ops.children(link.order, "meal")
                    ]
                }
            )
        return Response(
            {
                "fields": [
                    f
                    for f in schema("inquiry")
                    if f["name"] not in ("status", "active")
                ]
            }
        )

    @transaction.atomic
    def post(self, r, token):
        SessionAuthentication().enforce_csrf(r)
        link = self.link(token)
        require(link.channel == "Inquiry", "Read only")
        vals = parse(
            link.company,
            "inquiry",
            {k: v for k, v in r.data.items() if k not in ("status", "active")},
        )
        i = M.Inquiry.objects.create(company=link.company, **vals)
        log(None, i, "public inquiry")
        return Response({"reference": f"INQ-{i.pk:05}"}, 201)
