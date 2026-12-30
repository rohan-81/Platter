from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.db import connections, transaction
from rest_framework.exceptions import ValidationError

from . import models as M
from .catalog import get
from .operations import procurement
from .security import lock


@pytest.mark.django_db(transaction=True)
def test_concurrent_receipts():
    c = M.Company.objects.create(code="RACE", name="Concurrent")

    def add(cls, **values):
        return cls.objects.create(company=c, **values)

    user = add(
        M.Account, handle="owner", role=add(M.Role, name="Admin", administrator=True)
    )
    p = add(
        M.Purchase,
        status="Approved",
        supplier=add(
            M.Contact,
            name="Supplier",
            mobile="0000",
            category=add(M.ContactCategory, name="Supplier"),
        ),
    )
    add(
        M.PurchaseLine,
        purchase=p,
        material=add(
            M.Material,
            name="Rice",
            category=add(M.MaterialCategory, name="Food"),
            unit=add(M.Unit, name="Kg", symbol="kg"),
        ),
        quantity=10,
    )
    barrier = Barrier(2)

    def receive(_):
        try:
            barrier.wait(timeout=15)
            with transaction.atomic():
                lock(c)
                procurement(user, get(c, "purchase", p.pk), "receive")
            return True
        except ValidationError:
            return False
        finally:
            connections.close_all()

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(receive, [1, 2])) == [False, True]
    assert M.Movement.objects.filter(company=c).count() == 1
