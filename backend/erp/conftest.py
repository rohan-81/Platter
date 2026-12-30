import pytest

from . import models as m


@pytest.fixture
def user(db):
    c = m.Company.objects.create(code="TEST", name="Kitchen")
    role = m.Role.objects.create(company=c, name="Admin", administrator=True)
    return m.Account.objects.create(company=c, role=role, handle="owner")
