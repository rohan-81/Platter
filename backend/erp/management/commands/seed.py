import random
import secrets
from datetime import time, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.timezone import localdate

from erp import models as M
from erp import operations as ops


class Command(BaseCommand):
    help = "Create a synthetic local catering company once"

    @transaction.atomic
    def handle(self, **opts):
        if not settings.LOCAL_DEV:
            raise CommandError("Local development only")
        if M.Company.objects.filter(code="SAFFRON").exists():
            raise CommandError("Already seeded")
        c = M.Company.objects.create(
            name="Saffron Catering", code="SAFFRON", address="Ahmedabad, Gujarat"
        )

        def add(cls, **kw):
            return cls.objects.create(company=c, **kw)

        role = add(M.Role, name="Company Admin", administrator=True)
        user = add(
            M.Account, handle="admin", first_name="Aarav", last_name="Shah", role=role
        )
        key = secrets.token_urlsafe(18)
        user.set_password(key)
        user.save()
        for title, keys in {
            "Manager": "order meal contact inquiry dashboard selection dish eventtype mealtype requirement staffing cost",
            "Order Executive": "order meal contact inquiry dashboard dish selection mealtype eventtype",
            "Chef": "meal order selection requirement dashboard dish recipe ingredient",
            "Store Manager": "purchase material movement purchaseline contact unit materialcategory",
            "Accountant": "document payment order meal tax cost dashboard",
            "Read-Only User": "order contact dashboard meal inquiry",
        }.items():
            add(
                M.Role,
                name=title,
                rights={
                    k: ["view"]
                    if title == "Read-Only User"
                    else ["view", "create", "edit"]
                    for k in keys.split()
                },
            )
        rng = random.Random(17)
        cats = {
            v: add(M.ContactCategory, name=v, kind=v)
            for v, _ in M.ContactCategory._meta.get_field("kind").choices
        }

        def contact(name, kind="Customer"):
            return add(
                M.Contact,
                category=cats[kind],
                name=name,
                mobile=str(9000000000 + M.Contact.objects.count()),
            )

        chef = contact("Ishaan Patel", "Chef")
        manager = contact("Meera Shah", "Manager")
        vendor = contact("Grove Provisions", "Supplier")
        contact("Saffron Sweets", "Outside agency")
        kitchen = add(M.Kitchen, name="Main kitchen")
        godown = add(M.Godown, name="Central store")
        for n in ["Vegetarian", "Jain", "Vegan", "Gluten free"]:
            add(M.Diet, name=n)
        today = localdate()
        add(M.Shift, name="Day", start_time=time(8), end_time=time(16))
        gst = add(
            M.Tax,
            name="GST 5%",
            cgst="2.50",
            sgst="2.50",
            effective=today - timedelta(days=800),
        )
        gst.refresh_from_db()
        kg = add(M.Unit, name="Kilogram", symbol="kg")
        add(M.Unit, name="Gram", symbol="g", parent=kg, equivalent="0.001")
        for name in [
            "Food",
            "Grocery",
            "Vegetables",
            "Fruits",
            "Dairy",
            "Disposables",
            "Crockery",
            "Utensils",
        ]:
            add(M.MaterialCategory, name=name, kind=name)
        dishes = []
        for group, items in [
            ("Starters", ["Dhokla", "Paneer tikka", "Hara bhara kebab"]),
            (
                "Main course",
                [
                    "Jeera rice",
                    "Dal makhani",
                    "Paneer butter masala",
                    "Vegetable biryani",
                ],
            ),
            ("Desserts", ["Gulab jamun", "Shrikhand"]),
        ]:
            category = add(
                M.MenuCategory, name=group, main_course=group == "Main course"
            )
            for name in items:
                dish = add(
                    M.Dish,
                    name=name,
                    category=category,
                    chef=chef,
                    kitchen=kitchen,
                    godown=godown,
                    outsource=True,
                    price=rng.randrange(80, 250),
                )
                dishes.append(dish)
                recipe = add(M.Recipe, dish=dish, waste_percent=3)
                for mat in rng.sample(
                    [
                        "Rice",
                        "Paneer",
                        "Lentils",
                        "Potato",
                        "Cream",
                        "Tomato",
                        "Butter",
                        "Coriander",
                        "Flour",
                        "Sugar",
                        "Salt",
                        "Milk",
                    ],
                    3,
                ):
                    material, _ = M.Material.objects.get_or_create(
                        company=c,
                        name=mat,
                        defaults=dict(
                            unit=kg,
                            rate=rng.randrange(40, 310),
                            category=M.MaterialCategory.objects.filter(
                                company=c, name="Food"
                            ).get(),
                            default_supplier=vendor,
                        ),
                    )
                    add(
                        M.Ingredient,
                        recipe=recipe,
                        unit=kg,
                        material=material,
                        quantity=rng.randint(1, 12),
                    )
        types = {
            n: add(M.EventType, name=n)
            for n in [
                "Wedding",
                "Corporate",
                "Birthday",
                "Social",
                "Engagement",
                "Anniversary",
            ]
        }
        meals = [
            add(M.MealType, name=n, start_time=time(h), end_time=time(h + 3))
            for n, h in [
                ("Breakfast", 8),
                ("Lunch", 12),
                ("High tea", 15),
                ("Dinner", 19),
            ]
        ]
        names = [
            "Kapoor Wedding",
            "Meridian Summit",
            "Aanya’s Birthday",
            "Patel Engagement",
            "Shah Anniversary",
            "Trivedi Wedding",
            "Horizon Gala",
            "Mehta Reception",
            "Desai Wedding",
            "Orchid Brunch",
            "Diya’s Birthday",
            "Founders Dinner",
            "Verma Sangeet",
            "Rao Wedding",
            "Nexus Conference",
            "Joshi Reception",
            "Malhotra Wedding",
            "Team Luncheon",
            "Family Reunion",
            "Singh Engagement",
            "Riya’s Birthday",
            "Iyer Wedding",
            "Innovate Expo",
            "Charity Gala",
        ]
        venues = [
            "The Grand Orchid",
            "Riverfront Club",
            "Maple Gardens",
            "Royal Banquet Hall",
            "Courtyard Marriott",
            "Palm Meadows",
        ]
        customers = [
            contact(name)
            for name in [
                "Neha Kapoor",
                "Karan Mehta",
                "Aditya Rao",
                "Dhara Patel",
                "Nisha Shah",
                "Maya Trivedi",
                "Aarush Desai",
                "Arjun Joshi",
                "Aisha Verma",
                "Parth Jain",
            ]
        ]
        for i in range(80):
            day = today - timedelta(days=rng.randrange(-24, 195))
            if i < 24:
                day = today + timedelta(
                    days=[
                        0,
                        1,
                        3,
                        5,
                        7,
                        9,
                        12,
                        14,
                        17,
                        20,
                        22,
                        25,
                        -2,
                        -4,
                        -5,
                        -7,
                        -9,
                        -11,
                        -12,
                        -16,
                        -18,
                        -21,
                        -25,
                        -27,
                    ][i]
                )
            typ = [
                "Wedding",
                "Corporate",
                "Birthday",
                "Engagement",
                "Anniversary",
                "Wedding",
                "Corporate",
                "Social",
            ][i % 8]
            status = (
                "Completed"
                if day < today
                else "Confirmed"
                if i % 4 != 2
                else "Confirmed without menu"
            )
            if i >= 24 and i % 11 == 0:
                status = "Cancelled"
            o = add(
                M.Order,
                name=names[i % len(names)],
                event_type=types[typ],
                customer=customers[i % 10],
                manager=manager,
                chef=chef,
                venue=venues[i % 6],
                start=day,
                end=day,
                status=status,
                tax=gst,
            )
            mt = meals[[3, 1, 2, 3, 1, 3, 1, 3][i % 8]]
            meal = add(
                M.Meal,
                order=o,
                meal_type=mt,
                date=day,
                time=mt.start_time,
                guests=rng.randrange(5, 46) * 10,
                price=rng.choice([450, 600, 850, 1100]),
            )
            if status not in ("Confirmed without menu", "Cancelled"):
                for dish in rng.sample(dishes, 3):
                    add(
                        M.Selection,
                        meal=meal,
                        dish=dish,
                        chef=chef,
                        rate=dish.price,
                        kitchen=kitchen,
                        recipe=M.Recipe.objects.get(dish=dish),
                    )
                if status == "Completed":
                    o.status = "In progress"
                    o.save()
                    ops.sync(user, o, True)
                    ops.transition(user, o, "Completed")
            if i < 40:
                q = add(
                    M.Inquiry,
                    name=o.customer.name,
                    mobile=o.customer.mobile,
                    event=typ,
                    date=day,
                    guests=meal.guests,
                    venue=o.venue,
                    status="Converted"
                    if i % 3 == 0
                    else rng.choice(["New", "Contacted", "Proposal"]),
                )
                if q.status == "Converted":
                    o.inquiry = q
                    o.save()
        path = settings.ROOT / ".local/access.txt"
        path.parent.mkdir(exist_ok=True)
        with path.open("x") as f:
            path.chmod(0o600)
            f.write(
                f"Company code  SAFFRON\nUsername      admin\nPassword      {key}\n"
            )
        self.stdout.write("Synthetic account saved in .local/access.txt")
