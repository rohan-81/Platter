import html
import io

from django.http import HttpResponse
from openpyxl import Workbook, load_workbook
from rest_framework.response import Response

from .catalog import fields, save, scope
from .pdf import render_pdf
from .printouts import projected_html, EXTRA_STYLE, style_sheet
from .operations import E, balance
from .security import allowed, gate, require

GROUPS = {
    "selection": "Customer menu|Simple menu|Premium menu|Compact menu|Image-based menu|Bilingual menu|Kitchen menu|Manager menu|Ground menu|Menu with quantity|Menu without quantity|Dish counting report|Counter nameplate|Table menu|Standee menu",
    "requirement": "Raw material wise menu|Menu item wise raw material|Detailed raw material|Total raw material with category|Total raw material with price|Total raw material without price|Supplier-wise raw material|Chef-wise raw material|Time-wise raw material|Outside agency report|Agency assignment slip|General fixed material checklist|Crockery with quantity|Crockery without quantity|Kitchen crockery list|Wastage report|Supplier details report|Person-wise material",
    "staffing": "Labour report|Labour assignment slip|Chef assignment report",
    "order": "Booking report|Customer extra cost report|SOP document|Agreement document|Guest signature report|Customer complaint / feedback report",
    "dish": "Menu catalog",
    "ingredient": "Recipe report",
    "package": "Package report",
    "document": "Quotation|Proforma invoice|Invoice",
    "payment": "Payment receipt",
    "purchase": "Purchase order",
}
REPORTS = {n: k for k, names in GROUPS.items() for n in names.split("|")}


def import_sheet(r, k):
    require(k in ["material", "contact"], "Unsupported sheet")
    f = r.FILES["file"]
    require(f.size <= 2_000_000, "File too large")
    import zipfile

    with zipfile.ZipFile(f) as archive:
        require(
            sum(i.file_size for i in archive.infolist()) < 10_000_000,
            "Workbook too large",
        )
    f.seek(0)
    book = load_workbook(f, read_only=True, data_only=True)
    rows = iter(book.active.values)
    names = list(next(rows, []))
    require("name" in names and len(names) < 50, "Use exported headers")
    n = 0
    for values in rows:
        require(n < 1000, "Import up to 1,000 rows")
        data = {
            key: str(v) if key == "mobile" else v
            for key, v in zip(names, values)
            if key in fields(k) and v is not None
        }
        if data:
            save(r.user, k, data)
            n += 1
    return {"created": n}


def download(r, title, rows, key, notes="", language="en"):
    c = r.user.company
    layouts = scope(c, "layout", True).order_by("-default", "-id")
    layout = layouts.filter(kind=title).first() or layouts.filter(kind="All").first()
    hidden = {x.strip() for x in layout.hide_fields.split(",")} if layout else set()
    price_sensitive = {
        "material",
        "dish",
        "price",
        "supplierrate",
        "recipe",
        "ingredient",
        "package",
        "order",
        "meal",
        "selection",
        "requirement",
        "staffing",
        "purchase",
        "purchaseline",
        "document",
        "payment",
        "invoiceitem",
        "costsnapshot",
        "agencyrule",
        "labourrule",
        "charge",
    }
    if (layout and not layout.prices) or (
        (key in REPORTS or key in price_sensitive) and not allowed(r.user, "cost")
    ):
        hidden.update(
            "price rate total tax taxable discount cost profit amount extras balance paid credits subtotal".split()
        )
    defaults = {
        "hi": {
            "event": "कार्यक्रम",
            "date": "दिनांक",
            "customer": "ग्राहक",
            "meal": "भोजन",
            "category": "श्रेणी",
            "dish": "व्यंजन",
            "quantity": "मात्रा",
            "material": "सामग्री",
            "unit": "इकाई",
            "supplier": "आपूर्तिकर्ता",
            "venue": "स्थान",
            "guests": "अतिथि",
            "price": "मूल्य",
            "rate": "दर",
            "tax": "कर",
            "taxable": "कर योग्य",
            "subtotal": "उप-योग",
            "discount": "छूट",
            "total": "कुल",
            "paid": "भुगतान",
            "credits": "क्रेडिट",
            "balance": "शेष राशि",
            "amount": "राशि",
            "status": "स्थिति",
            "manager": "प्रबंधक",
            "chef": "रसोइया",
            "agency": "एजेंसी",
            "kitchen": "रसोई",
            "godown": "गोदाम",
            "notes": "टिप्पणियाँ",
            "english": "अंग्रेज़ी",
            "hindi": "हिन्दी",
            "gujarati": "गुजराती",
            "description": "विवरण",
            "counter": "काउंटर",
            "serving": "परोसना",
            "place": "जगह",
            "role": "भूमिका",
            "shift": "शिफ्ट",
            "required": "आवश्यक",
            "assigned": "नियुक्त",
            "phone": "फ़ोन",
            "address": "पता",
            "email": "ईमेल",
            "time": "समय",
            "waste_percent": "अपव्यय %",
            "number": "क्रमांक",
            "item": "मद",
            "receipt": "रसीद",
            "invoice": "बिल",
            "type": "प्रकार",
            "reference": "संदर्भ",
            "po": "खरीद आदेश",
            "extras": "अतिरिक्त शुल्क",
            "package": "पैकेज",
            "version": "संस्करण",
            "signature": "हस्ताक्षर",
            "feedback": "प्रतिक्रिया",
            "checked": "जाँचा गया",
        },
        "gu": {
            "event": "પ્રસંગ",
            "date": "તારીખ",
            "customer": "ગ્રાહક",
            "meal": "ભોજન",
            "category": "શ્રેણી",
            "dish": "વાનગી",
            "quantity": "જથ્થો",
            "material": "સામગ્રી",
            "unit": "એકમ",
            "supplier": "પુરવઠાકાર",
            "venue": "સ્થળ",
            "guests": "મહેમાનો",
            "price": "કિંમત",
            "rate": "ભાવ",
            "tax": "કર",
            "taxable": "કરપાત્ર",
            "subtotal": "પેટા કુલ",
            "discount": "વળતર",
            "total": "કુલ",
            "paid": "ચૂકવેલ",
            "credits": "ક્રેડિટ",
            "balance": "બાકી રકમ",
            "amount": "રકમ",
            "status": "સ્થિતિ",
            "manager": "વ્યવસ્થાપક",
            "chef": "રસોઇયા",
            "agency": "એજન્સી",
            "kitchen": "રસોડું",
            "godown": "ગોડાઉન",
            "notes": "નોંધો",
            "english": "અંગ્રેજી",
            "hindi": "હિન્દી",
            "gujarati": "ગુજરાતી",
            "description": "વિગત",
            "counter": "કાઉન્ટર",
            "serving": "પીરસવાનું",
            "place": "જગ્યા",
            "role": "ભૂમિકા",
            "shift": "પાળી",
            "required": "જરૂરી",
            "assigned": "ફાળવેલ",
            "phone": "ફોન",
            "address": "સરનામું",
            "email": "ઈમેલ",
            "time": "સમય",
            "waste_percent": "બગાડ %",
            "number": "નંબર",
            "item": "વસ્તુ",
            "receipt": "રસીદ",
            "invoice": "બિલ",
            "type": "પ્રકાર",
            "reference": "સંદર્ભ",
            "po": "ખરીદી ઓર્ડર",
            "extras": "વધારાનો ખર્ચ",
            "package": "પેકેજ",
            "version": "આવૃત્તિ",
            "signature": "સહી",
            "feedback": "પ્રતિભાવ",
            "checked": "તપાસાયેલ",
        },
    }
    labels = dict(defaults.get(language, {}))
    labels.update(
        {
            l.field: getattr(l, {"hi": "hindi", "gu": "gujarati"}.get(language, "name"))
            or l.name
            for l in scope(c, "label", True)
        }
    )
    if key not in REPORTS and r.GET.get("file") == "pdf":
        hidden.update(
            [
                "image",
                "revision",
                "created_at",
                "priority",
                "active",
                "hindi",
                "gujarati",
            ]
        )
        if len(rows) > 0:
            rows = [{k: v for k, v in row.items() if v or v == 0} for row in rows]
    cols = list(
        dict.fromkeys(
            n
            for row in rows
            for n in row
            if n not in hidden | {"token", "logo", "snapshot"}
        )
    )
    headers = [labels.get(n, n.replace("_", " ").title()) for n in cols]
    values = [[str(row[n]) if row.get(n) != None else "" for n in cols] for row in rows]
    fmt = r.GET.get("file", "preview")
    require(fmt in ("preview", "xlsx", "pdf"), "Unsupported file format")
    if fmt == "preview":
        return Response(dict(title=title, columns=headers, values=values, notes=notes))
    if fmt == "xlsx":
        book = Workbook()
        for line in [cols if key not in REPORTS else headers, *values]:
            book.active.append(
                [
                    ("'" + v if v.lstrip().startswith(("=", "+", "-", "@")) else v)
                    for v in line
                ]
            )
        style_sheet(book.active, cols)
        output = io.BytesIO()
        book.save(output)
        return HttpResponse(
            output.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": 'attachment; filename="platter.xlsx"'},
        )
    esc = html.escape
    size = layout.page if layout else "A4"
    orient = (
        "landscape"
        if (layout and layout.landscape) or (not layout and len(cols) > 7)
        else "portrait"
    )
    big = title in ["Standee menu", "Counter nameplate", "Premium menu", "Table menu"]
    font = 16 if big else 8 if title == "Compact menu" else 10
    body = f"""<style>@page{{size:{size} {orient};margin:15mm;@bottom-right{{content:counter(page)}}}}body{{font:{font}pt "Noto Sans","Noto Sans Gujarati","Noto Sans Devanagari";color:#183040}}h1{{color:#00785c}}table{{border-collapse:collapse;width:100%;table-layout:fixed}}th,td{{text-align:left;padding:6px;overflow-wrap:anywhere;border-bottom:1px solid #dde3e3}}tr{{break-inside:avoid}}th{{background:#daf3ea}}img{{height:52px}}</style>"""
    if c.logo:
        body += f'<img src="{esc(c.logo)}">'
    body += EXTRA_STYLE
    body += f"<h2>{esc(c.name)}</h2>{esc(c.address)} {esc(c.gstin)}<p>{esc(layout.header if layout else '')}</p><h1>{esc(labels.get(title, title))}</h1>"
    body += projected_html(
        title,
        cols,
        headers,
        values,
        {i for i, row in enumerate(rows) if "total" in row},
    )
    body += notes + "<p>" + esc(layout.footer if layout else "") + "</p>"
    try:
        pdf_bytes = render_pdf(body)
    except RuntimeError as exc:
        return Response({"error": str(exc)}, status=503)

    return HttpResponse(
        pdf_bytes,
        content_type="application/pdf",
        headers={"Content-Disposition": 'inline; filename="platter.pdf"'},
    )


def report(r):
    p = r.GET
    u = r.user
    c = u.company
    title = p.get("name", "Booking report")
    require(title in REPORTS, "Select a report")
    key = REPORTS[title]
    gate(u, title, "view", True)
    require(
        p.get("file", "preview") in ("preview", "pdf", "xlsx"),
        "Unsupported file format",
    )
    if p.get("file") in ["pdf", "xlsx"]:
        gate(u, title, "print" if p["file"] == "pdf" else "export", True)
    lang = p.get("language", "en")

    def name(obj):
        if obj is None:
            return ""
        return (
            getattr(obj, {"gu": "gujarati", "hi": "hindi"}.get(lang, "name"), "")
            or obj.name
        )

    orders = scope(c, "order")
    for arg, lookup in dict(
        order="pk",
        start="start__gte",
        end="start__lte",
        manager="manager",
        customer="customer",
        venue="venue__icontains",
        status="status",
    ).items():
        if p.get(arg):
            orders = orders.filter(**{lookup: p[arg]})
    q = scope(c, key, True)
    rows = []
    if key in ("selection", "requirement", "staffing"):
        q = q.filter(meal__active=True, meal__archived=False)
        q = q.filter(meal__order__in=orders)
        filters = {"meal": "meal", "meal_type": "meal__meal_type"}
        if key == "selection":
            filters.update(
                category="dish__category",
                kitchen="kitchen",
                godown="godown",
                agency="agency",
            )
        if key == "requirement":
            filters.update(
                materialcategory="material__category",
                supplier="supplier",
                agency="agency",
                godown="godown",
                kitchen="selection__kitchen",
            )
        if key == "staffing":
            filters.update(agency="agency")
        for arg, n in filters.items():
            if p.get(arg):
                q = q.filter(**{n: p[arg]})
        for x in q.select_related("meal__order", "meal__meal_type"):
            meal = x.meal
            o = meal.order
            d = dict(event=o.name, date=meal.date, meal=name(meal.meal_type))
            if key == "selection":
                d.update(category=name(x.dish.category), dish=name(x.dish))
                if title == "Image-based menu":
                    d.update(image=x.dish.image)
                if title == "Bilingual menu":
                    d.update(
                        english=x.dish.name,
                        hindi=x.dish.hindi,
                        gujarati=x.dish.gujarati,
                    )
                if title in ["Kitchen menu", "Manager menu", "Ground menu"]:
                    d.update(
                        chef=name(x.chef),
                        kitchen=name(x.kitchen),
                        place=x.place,
                        notes=x.notes,
                    )
                if title in [
                    "Menu with quantity",
                    "Kitchen menu",
                    "Dish counting report",
                ]:
                    d.update(quantity=x.quantity, guests=meal.guests)
                if title == "Premium menu":
                    d.update(description=x.dish.description)
                if title == "Manager menu":
                    d.update(manager=name(o.manager), guests=meal.guests, venue=o.venue)
                if title == "Ground menu":
                    d.update(counter=meal.counter, serving=meal.serving, venue=o.venue)
                if title == "Dish counting report":
                    d.update(counter=meal.counter)
                if title == "Table menu":
                    d = dict(
                        counter=meal.counter,
                        category=name(x.dish.category),
                        dish=name(x.dish),
                    )
                if title in ["Standee menu", "Counter nameplate"]:
                    d = dict(counter=meal.counter, dish=name(x.dish))
                if title in ["Simple menu", "Compact menu"]:
                    d = dict(meal=d["meal"], dish=d["dish"])
            if key == "staffing":
                if title.startswith("Chef") and x.kind != "Chef":
                    continue
                d.update(
                    role=x.kind,
                    shift=name(x.shift),
                    required=x.required,
                    assigned=", ".join(name(a) for a in x.people.all()),
                    notes=x.notes,
                )
                if "slip" in title:
                    d["signature"] = "____________"
            if key == "requirement":
                if ("agency" in title.lower()) != bool(x.agency):
                    continue
                if "crockery" in title.lower() and x.category not in [
                    "Crockery",
                    "Utensils",
                ]:
                    continue
                if title.startswith("General") and x.category != "Fixed":
                    continue
                d.update(
                    material=name(x.material) or x.name,
                    quantity=x.quantity,
                    unit=x.unit,
                )
                if "without quantity" in title:
                    d.pop("quantity")
                if title == "Person-wise material":
                    d["quantity"] = E.rounded(x.quantity / meal.guests, "0.0001")
                if "agency" in title.lower():
                    d.update(agency=name(x.agency))
                if title == "Agency assignment slip":
                    d["signature"] = "____________"
                if title == "General fixed material checklist":
                    d["checked"] = "[   ]"
                if title == "Kitchen crockery list":
                    d["godown"] = name(x.godown)
                if title == "Detailed raw material":
                    d.update(
                        godown=name(x.godown),
                        supplier=name(x.supplier),
                        time=x.required_at,
                    )
                if "Supplier" in title:
                    d.update(
                        supplier=name(x.supplier),
                        phone=x.supplier.mobile if x.supplier else "",
                    )
                if title == "Supplier details report" and x.supplier:
                    d.update(address=x.supplier.address, email=x.supplier.email)
                if "Chef" in title:
                    d.update(chef=name(x.selection.chef) if x.selection else "")
                if "Time" in title:
                    d.update(time=x.required_at)
                if "Wastage" in title:
                    d.update(
                        waste_percent=x.selection.recipe.waste_percent
                        if x.selection and x.selection.recipe
                        else 0
                    )
                if title in [
                    "Detailed raw material",
                    "Menu item wise raw material",
                    "Raw material wise menu",
                ]:
                    d.update(
                        dish=name(x.selection.dish) if x.selection else "",
                        category=x.category,
                    )
                if "Total raw" in title:
                    d = dict(material=d["material"], unit=x.unit, quantity=x.quantity)
                    if "category" in title:
                        d.update(category=x.category)
                    if "price" in title and "without" not in title:
                        d.update(total=E.rounded(x.quantity * x.rate))
            rows.append(d)
        if title.startswith("Total raw"):
            grouped = {}
            for d in rows:
                group = tuple(v for k, v in d.items() if k not in ["quantity", "total"])
                if group not in grouped:
                    grouped[group] = d
                else:
                    for k in ["quantity", "total"]:
                        if k in d:
                            grouped[group][k] += d[k]
            rows = list(grouped.values())
        sort = next(
            (
                n
                for n in ["supplier", "chef", "time", "agency", "dish", "material"]
                if title.lower().startswith(n)
                or n == "dish"
                and title.startswith("Menu item")
            ),
            None,
        )
        if sort:
            rows.sort(key=lambda x: str(x.get(sort, "")))
    elif key == "order":
        for o in orders:
            d = dict(
                event=o.name,
                date=o.start,
                customer=name(o.customer),
                venue=o.venue,
                status=o.status,
            )
            if title == "Booking report":
                d.update(manager=name(o.manager), chef=name(o.chef))
            if title == "Customer extra cost report":
                d.update(extras=o.extras)
            if "signature" in title or "feedback" in title:
                d["signature" if "signature" in title else "feedback"] = (
                    "_________________"
                )
            rows.append(d)
    elif key == "document":
        for x in q.filter(order__in=orders, kind=title):
            if p.get("document") and str(x.pk) != p["document"]:
                continue
            snap = x.snapshot
            for line in snap["lines"]:
                rows.append(
                    dict(
                        number=x.number,
                        customer=snap["customer"],
                        date=snap["date"],
                        item=line["name"],
                        **{
                            k: line.get(k)
                            for k in ("guests", "price", "taxable", "tax")
                        },
                    )
                )
            rows.append(
                dict(
                    number=x.number,
                    item="Total",
                    discount=snap["discount"],
                    total=snap["total"],
                    **balance(x),
                )
            )
    elif key == "payment":
        for x in q.filter(document__order__in=orders):
            if p.get("payment") and p["payment"] != str(x.pk):
                continue
            rows.append(
                dict(
                    receipt=x.pk,
                    date=x.created_at,
                    invoice=x.document.number,
                    type=x.kind,
                    amount=x.amount,
                    reference=x.reference,
                )
            )
    elif key == "purchase":
        for field, lookup in [
            ("start", "date__date__gte"),
            ("end", "date__date__lte"),
            ("supplier", "supplier"),
        ]:
            if p.get(field):
                q = q.filter(**{lookup: p[field]})
        for x in q:
            if p.get("purchase") and p["purchase"] != str(x.pk):
                continue
            for line in scope(c, "purchaseline", True).filter(purchase=x):
                rows.append(
                    dict(
                        po=x.pk,
                        supplier=name(x.supplier),
                        status=x.status,
                        material=name(line.material),
                        quantity=line.quantity,
                        rate=line.rate,
                        total=E.rounded(line.quantity * line.rate),
                    )
                )
            if x.totals:
                rows.append(
                    dict(
                        po=x.pk,
                        supplier=name(x.supplier),
                        status=x.status,
                        material="Total",
                        quantity="",
                        rate=x.totals.get("tax", ""),
                        total=x.totals.get("total", ""),
                    )
                )
    else:
        if key == "dish" and p.get("category"):
            q = q.filter(category=p["category"])
        if key == "ingredient":
            if p.get("materialcategory"):
                q = q.filter(material__category=p["materialcategory"])
            if p.get("category"):
                q = q.filter(recipe__dish__category=p["category"])
        for x in q:
            if key == "dish":
                rows.append(
                    dict(dish=name(x), category=name(x.category), price=x.price)
                )
            if key == "ingredient":
                rows.append(
                    dict(
                        dish=name(x.recipe.dish),
                        version=x.recipe_id,
                        material=name(x.material),
                        quantity=x.quantity,
                        unit=x.unit.symbol,
                    )
                )
            if key == "package":
                rows.append(dict(package=name(x), price=x.price, notes=x.notes))
    kind = {
        "SOP document": "SOP",
        "Agreement document": "Agreement",
        "Quotation": "Billing",
        "Invoice": "Billing",
        "Proforma invoice": "Billing",
        "General fixed material checklist": "Fixed",
    }.get(title, "Crockery" if "crockery" in title.lower() else "Booking")
    notes = ""
    for group in [kind, "Terms"] if key in ["document", "order"] else [kind]:
        templates = (
            scope(c, "template", True).filter(kind=group).order_by("-default", "-id")
        )
        template = (
            templates.filter(order=p["order"]).first() if p.get("order") else None
        ) or templates.filter(order=None).first()
        if template:
            notes += (
                getattr(template, {"hi": "body_hi", "gu": "body_gu"}.get(lang, "body"))
                or template.body
            )
    return download(r, title, rows, title, notes, lang)
