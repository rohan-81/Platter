import secrets
import uuid
from decimal import Decimal

from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models as m
from django.utils import timezone


def fk(model, optional=False, **kw):
    return m.ForeignKey(
        model,
        on_delete=m.PROTECT,
        null=optional,
        blank=optional,
        related_name="+",
        **kw,
    )


def string(optional=True, **kw):
    return m.CharField(max_length=200, blank=optional, **kw)


def text():
    return m.TextField(blank=True)


def choice(values, **kw):
    values = values.split("|")
    return string(False, choices=[(v, v) for v in values], default=values[0], **kw)


def flag(default=False):
    return m.BooleanField(default=default)


def amount(default=0, digits=2, minimum=0, maximum=None):
    checks = [MinValueValidator(Decimal(str(minimum)))]
    if maximum:
        checks.append(MaxValueValidator(maximum))
    return m.DecimalField(
        max_digits=16, decimal_places=digits, default=default, validators=checks
    )


def qty(default=1):
    return amount(default, 4, 0.0001)


def count(default=1):
    return m.PositiveIntegerField(default=default, validators=[MinValueValidator(1)])


def multi():
    return m.JSONField(default=dict, blank=True)


def token():
    return secrets.token_urlsafe(32)


class Company(m.Model):
    code = string(False, unique=True)
    name = string(False)
    logo = text()
    address = text()
    gstin = string()
    active = flag(True)
    settings = multi()


class Role(m.Model):
    company = fk(Company)
    name = string(False)
    rights = multi()
    reports = multi()
    administrator = flag()

    class Meta:
        unique_together = ("company", "name")


class Account(AbstractUser):
    username = string(False, unique=True, default=uuid.uuid4)
    company = fk(Company)
    role = fk(Role)
    handle = string(False)
    epoch = m.PositiveIntegerField(default=0)
    platform_admin = flag()

    def __str__(self):
        return f"{self.handle} ({self.company.code})"

    class Meta:
        unique_together = ("company", "handle")


class Record(m.Model):
    company = fk(Company)
    active = flag(True)
    archived = flag()
    created_by = fk(Account, True)
    updated_by = fk(Account, True)
    created_at = m.DateTimeField(auto_now_add=True)
    updated_at = m.DateTimeField(auto_now=True)
    revision = count()

    class Meta:
        abstract = True


class Named(Record):
    name = string(False)
    hindi = string()
    gujarati = string()
    priority = m.PositiveIntegerField(default=0)

    class Meta:
        abstract = True
        constraints = [
            m.UniqueConstraint(
                m.functions.Lower("name"),
                "company",
                condition=m.Q(archived=False),
                name="%(class)s_name",
            )
        ]


class Audit(m.Model):
    company = fk(Company)
    actor = fk(Account, True)
    action = string(False)
    resource = string(False)
    object_id = m.PositiveBigIntegerField()
    timestamp = m.DateTimeField(auto_now_add=True)
    details = multi()

    class Meta:
        indexes = [m.Index(fields=["company", "resource", "object_id"])]


class ContactCategory(Named):
    kind = choice(
        "Customer|Manager|Chef|Employee|Outside agency|Transportation|Supplier|Vendor"
    )


class Contact(Named):
    category = fk(ContactCategory)
    business_name = string()
    mobile = string(False)
    alternate = string()
    email = m.EmailField(blank=True)
    address = text()
    gstin = string()
    notes = text()

    class Meta:
        constraints = [
            m.UniqueConstraint(
                "company", "mobile", condition=m.Q(archived=False), name="unique_mobile"
            )
        ]


class Unit(Named):
    symbol = string(False)
    parent = fk("self", True)
    equivalent = qty()


class MaterialCategory(Named):
    kind = choice(
        "Food|Grocery|Vegetables|Fruits|Dairy|Disposables|Crockery|Utensils|Other"
    )


class Material(Named):
    category = fk(MaterialCategory)
    unit = fk(Unit)
    rate = amount()
    fixed = flag()
    default_supplier = fk(Contact, True)


class SupplierRate(Record):
    material = fk(Material)
    supplier = fk(Contact)
    rate = amount()
    effective = m.DateField(default=timezone.localdate)


class MenuCategory(Named):
    image = text()
    main_course = flag()


class Subcategory(Named):
    category = fk(MenuCategory)


class Kitchen(Named):
    notes = text()


class Godown(Named):
    address = text()


class Tag(Named):
    pass


class Dish(Named):
    description = text()
    category = fk(MenuCategory)
    subcategory = fk(Subcategory, True)
    food = choice("Vegetarian|Vegan|Non-vegetarian|Jain")
    tags = m.ManyToManyField(Tag, blank=True)
    image = text()
    price = amount()
    kitchen = fk(Kitchen, True)
    godown = fk(Godown, True)
    chef = fk(Contact, True)
    outsource = flag()
    served_with = m.ManyToManyField("self", symmetrical=False, blank=True)


class Recipe(Record):
    dish = fk(Dish)
    base_guests = count(100)
    yield_percent = amount(100, 2, 0.01)
    waste_percent = amount()


class Ingredient(Record):
    recipe = fk(Recipe)
    material = fk(Material)
    unit = fk(Unit)
    quantity = qty()
    from_guests = count()
    to_guests = count(1000000)
    fixed = flag()
    rate = m.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )


class Timed(Named):
    start_time = m.TimeField()
    end_time = m.TimeField()

    class Meta:
        abstract = True


class MealType(Timed):
    pass


class Shift(Timed):
    pass


class Diet(Named):
    notes = text()


class EventType(Named):
    pass


class Package(Named):
    price = amount()
    vegetarian = flag(True)
    notes = text()
    hindi_notes = text()
    gujarati_notes = text()


class PackageItem(Record):
    package = fk(Package)
    category = fk(MenuCategory)
    limit = count()
    selected = m.ManyToManyField(Dish, blank=True, related_name="+")
    optional = m.ManyToManyField(Dish, blank=True, related_name="+")


class Inquiry(Record):
    name = string(False)
    mobile = string(False)
    email = m.EmailField(blank=True)
    event = string(False)
    date = m.DateField()
    venue = string(False)
    guests = count()
    meals = text()
    budget = amount()
    notes = text()
    status = choice("New|Contacted|Proposal|Lost|Converted")


class FollowUp(Record):
    inquiry = fk(Inquiry)
    notes = m.TextField()
    next_date = m.DateField(null=True, blank=True)


class Tax(Named):
    cgst = amount(0, 2, 0, 100)
    sgst = amount(0, 2, 0, 100)
    igst = amount(0, 2, 0, 100)
    effective = m.DateField(default=timezone.localdate)


STATES = [
    "Draft",
    "Inquiry",
    "Confirmed without menu",
    "Confirmed",
    "Preparation",
    "Ready",
    "In progress",
    "Completed",
    "Cancelled",
]


class Order(Record):
    name = string(False)
    customer = fk(Contact)
    manager = fk(Contact, True)
    chef = fk(Contact, True)
    event_type = fk(EventType)
    meeting = m.DateField(blank=True, null=True)
    start = m.DateField(db_index=True)
    end = m.DateField()
    venue = string(False)
    location = string()
    party_plot = string()
    hindi_address = text()
    gujarati_address = text()
    reference = string()
    bride = string()
    groom = string()
    notes = text()
    discount = amount()
    extras = amount()
    tax = fk(Tax, True)
    interstate = flag()
    status = choice("|".join(STATES))
    inquiry = m.OneToOneField(Inquiry, on_delete=m.PROTECT, null=True, blank=True)
    synced = flag()
    final = multi()

    class Meta:
        constraints = [
            m.CheckConstraint(condition=m.Q(end__gte=m.F("start")), name="valid_dates")
        ]


class Meal(Record):
    order = fk(Order)
    meal_type = fk(MealType)
    date = m.DateField()
    time = m.TimeField()
    guests = count()
    price = amount()
    counter = string()
    serving = string()
    diet = fk(Diet, True)
    requirements = text()
    tax = fk(Tax, True)
    package = fk(Package, True)


class Selection(Record):
    meal = fk(Meal)
    dish = fk(Dish)
    quantity = qty()
    rate = amount()
    notes = text()
    mode = choice("In-house|Outsourced")
    chef = fk(Contact, True)
    agency = fk(Contact, True)
    kitchen = fk(Kitchen, True)
    godown = fk(Godown, True)
    preparation = m.DateTimeField(null=True, blank=True)
    place = string()
    adjustment = amount(0, 2, -99, 1000)
    persons = m.PositiveIntegerField(default=0)
    recipe = fk(Recipe, True)
    agency_rate = amount()

    class Meta:
        constraints = [
            m.UniqueConstraint(
                "meal", "dish", condition=m.Q(archived=False), name="meal_dish"
            )
        ]


class Requirement(Record):
    selection = fk(Selection, True)
    meal = fk(Meal)
    material = fk(Material, True)
    supplier = fk(Contact, True)
    agency = fk(Contact, True)
    godown = fk(Godown, True)
    required_at = m.DateTimeField(null=True, blank=True)
    category = string()
    name = string(False)
    unit = string()
    calculated = amount(0, 4)
    quantity = amount(0, 4)
    rate = amount()
    reason = string()
    approved = flag()

    class Meta:
        constraints = [
            m.CheckConstraint(condition=m.Q(quantity__gte=0), name="nonnegative_qty")
        ]


class Staffing(Record):
    meal = fk(Meal)
    kind = choice("Kitchen|Chef|Serving|Manager|Agency|Transport|Other")
    shift = fk(Shift, True)
    people = m.ManyToManyField(Contact, blank=True)
    agency = fk(Contact, True)
    required = count()
    basis = choice("Shift|Hourly|Fixed|Per guest")
    hours = qty()
    rate = amount()
    notes = text()
    approved = flag()


class Purchase(Record):
    supplier = fk(Contact)
    date = m.DateTimeField(default=timezone.now)
    discount = amount()
    tax = fk(Tax, True)
    interstate = flag()
    notes = text()
    status = choice("Pending|Approved|Received")
    totals = multi()


class PurchaseLine(Record):
    purchase = fk(Purchase)
    material = fk(Material)
    quantity = qty()
    rate = amount()


class Movement(Record):
    line = m.OneToOneField(PurchaseLine, on_delete=m.PROTECT)
    material = fk(Material)
    quantity = qty()


class Document(Record):
    order = fk(Order)
    number = string(False)
    kind = choice("Quotation|Proforma invoice|Invoice")
    snapshot = multi()

    class Meta:
        unique_together = ("company", "number")
        constraints = [
            m.UniqueConstraint(
                "order", condition=m.Q(kind="Invoice"), name="one_invoice"
            )
        ]


class Payment(Record):
    document = fk(Document)
    kind = choice("Payment|Advance|Refund|Cancellation credit")
    amount = amount(0, 2, 0.01)
    reference = string()


class Link(Record):
    token = string(False, unique=True, default=token)
    order = fk(Order, True)
    channel = choice("Inquiry|Menu")
    expires = m.DateTimeField()
    opened = m.DateTimeField(null=True, blank=True)


class Template(Named):
    kind = string(False)
    order = fk(Order, True)
    body = text()
    body_hi = text()
    body_gu = text()
    default = flag()


class Charge(Named):
    amount = amount()


class Holiday(Named):
    date = m.DateField()
    kind = string()
    image = text()


class Range(Named):
    from_guests = count()
    to_guests = count()
    default = flag()

    class Meta:
        abstract = True


class Ratio(Range):
    applicable = count()


class Crockery(Range):
    material = fk(Material)
    quantity = qty()


class Price(Range):
    dish = fk(Dish)
    price = amount()


class LabourRule(Range):
    kind = choice("Kitchen|Chef|Serving|Manager|Agency|Transport|Other")
    shift = fk(Shift, True)
    required = count()
    rate = amount()


class AgencyRule(Range):
    agency = fk(Contact)
    dish = fk(Dish)
    unit = fk(Unit)
    quantity = qty()
    rate = amount()


class Layout(Named):
    kind = string(False)
    header = string()
    footer = string()
    page = choice("A4|A5|A6")
    landscape = flag()
    prices = flag(True)
    hide_fields = string()
    default = flag()


class Label(Named):
    field = string(False)


class InvoiceItem(Record):
    document = fk(Document)
    name = string(False)
    guests = m.PositiveIntegerField(default=0)
    price = amount()
    total = amount()
    taxable = amount()
    tax = amount()


class MenuVersion(Record):
    meal = fk(Meal)
    snapshot = m.JSONField(default=list)


class CostSnapshot(Record):
    order = fk(Order)
    final = flag()
    totals = multi()


class StockReservation(Record):
    order = fk(Order)
    meal = fk(Meal)
    requirement = fk(Requirement, True)
    material = fk(Material)
    quantity = qty()
    consumed = flag()
    released = flag()

    class Meta:
        indexes = [
            m.Index(fields=["company", "material", "consumed", "released"]),
            m.Index(fields=["company", "order"]),
        ]


class TemplateVersion(Record):
    template = fk(Template)
    version_number = count()
    name = string(False)
    hindi = string()
    gujarati = string()
    body = text()
    body_hi = text()
    body_gu = text()
    default = flag()
    reason = string()

    class Meta:
        unique_together = ("template", "version_number")


class PlatformSetting(m.Model):
    key = string(False, unique=True)
    value = multi()
    updated_by = fk(Account, True)
    updated_at = m.DateTimeField(auto_now=True)


class PlatformAudit(m.Model):
    actor = fk(Account, True)
    action = string(False)
    target_company = fk(Company, True)
    timestamp = m.DateTimeField(auto_now_add=True)
    details = multi()
