import pytest
from rest_framework.exceptions import ValidationError

from .catalog import save


def test_masters(user):
    kg = save(user, "unit", {"name": "Kilogram", "symbol": "kg"})
    assert kg.company == user.company
    with pytest.raises(ValidationError):
        save(user, "unit", {"name": "kilogram", "symbol": "kg"})


def test_overlap(user):
    save(user, "ratio", dict(name="Small", from_guests=1, to_guests=100, applicable=50))
    with pytest.raises(ValidationError):
        save(
            user,
            "ratio",
            dict(name="Medium", from_guests=100, to_guests=150, applicable=120),
        )


def test_rule_defaults(user):
    from .engine import applicable, matching
    from types import SimpleNamespace as Rule

    default = save(
        user,
        "ratio",
        dict(name="Small", from_guests=1, to_guests=10, applicable=10, default=True),
    )
    medium = save(
        user, "ratio", dict(name="Large", from_guests=20, to_guests=40, applicable=30)
    )
    assert applicable(15, [default, medium]) == 10
    assert applicable(20, [medium, default]) == 30
    with pytest.raises(ValidationError, match="one active default"):
        save(
            user,
            "ratio",
            dict(
                name="Large default",
                from_guests=41,
                to_guests=50,
                applicable=45,
                default=True,
            ),
        )
    a = Rule(kind="Chef", from_guests=10, to_guests=20, default=True)
    b = Rule(kind="Serving", from_guests=5, to_guests=12, default=True)
    override = Rule(kind="Serving", from_guests=13, to_guests=50, default=False)
    assert matching(40, [a, b, override], "kind") == [a, override]
