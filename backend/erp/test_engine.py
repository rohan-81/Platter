from types import SimpleNamespace as S

import pytest

from .engine import D, applicable, bill, conversion, costs, requirement, rounded


def test_rounding_and_billing():
    assert rounded("1.005") == D("1.01")
    r = bill([(D(100), 5), (D(100), 10)], D(10))
    assert r["total"] == D("204.25")
    assert sum(x["taxable"] for x in r["lines"]) == 190
    with pytest.raises(ValueError):
        bill([], 1)


def test_units():
    kg = S(pk=1, parent_id=None)
    g = S(pk=2, parent_id=1, parent=kg, equivalent=D("0.001"))
    assert conversion(g, kg) == D("0.001")
    assert conversion(kg, g) == 1000
    with pytest.raises(ValueError):
        conversion(g, S(pk=4, parent_id=None))


def test_ranges():
    rules = [S(from_guests=50, to_guests=100, applicable=80)]
    assert applicable(100, rules) == 80 and applicable(101, rules) == 101
    assert requirement(D(500), 80, 100, 80, 10, D("0.001")) == D("0.55")
    assert requirement(D(5), 10, 100, 100, 0, fixed=True) == 5
    with pytest.raises(ValueError):
        requirement(1, 1, 0, 100, 1)


def test_costs():
    assert costs({"Kitchen": D("100"), "Food": D("20.25")}, 10, D(150))["margin"] == D(
        "19.83"
    )
