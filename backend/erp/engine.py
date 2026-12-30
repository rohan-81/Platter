"""Pure decimal computations. All monetary boundaries round half up."""

from decimal import ROUND_HALF_UP
from decimal import Decimal as D


def rounded(value, places="0.01"):
    return D(value).quantize(D(places), rounding=ROUND_HALF_UP)


def conversion(source, target):
    def root(u):
        seen = set()
        factor = D(1)
        while u.parent_id:
            if u.pk in seen:
                raise ValueError("Circular conversion")
            seen.add(u.pk)
            factor *= u.equivalent
            u = u.parent
        return u.pk, factor

    a, x = root(source)
    b, y = root(target)
    if a != b:
        raise ValueError("Incompatible units")
    return x / y


def matching(guests, rules, *dimensions):
    """An inclusive match wins over the group's optional default in a gap."""
    choices = {}
    for rule in rules:
        group = tuple(getattr(rule, k) for k in dimensions)
        if rule.from_guests <= guests <= rule.to_guests:
            choices[group] = rule
        elif getattr(rule, "default", False):
            choices.setdefault(group, rule)
    return list(choices.values())


def applicable(guests, rules):
    found = matching(guests, rules)
    return found[0].applicable if found else guests


def requirement(base, guests, base_guests, yield_percent, waste, factor=1, fixed=False):
    if min(base_guests, yield_percent, factor) <= 0 or min(base, guests, waste) < 0:
        raise ValueError("Invalid ingredient inputs")
    scale = D(1) if fixed else D(guests) / base_guests
    return rounded(base * scale * factor * (100 + waste) / yield_percent, "0.0001")


def bill(lines, discount):
    """Allocate discount cumulatively to avoid residual paisa across lines."""
    subtotal = sum((rounded(x[0]) for x in lines), D(0))
    if not 0 <= discount <= subtotal:
        raise ValueError("Discount exceeds subtotal")
    used = running = tax = D(0)
    items = []
    for total, percent in lines:
        total = rounded(total)
        running += total
        target = rounded(discount * running / subtotal) if subtotal else D(0)
        taxable = total - target + used
        levy = rounded(taxable * percent / 100)
        items.append(dict(total=total, taxable=taxable, tax=levy))
        tax += levy
        used = target
    return dict(
        subtotal=subtotal,
        discount=discount,
        taxable=subtotal - discount,
        tax=tax,
        total=subtotal - discount + tax,
        lines=items,
    )


def costs(groups, guests, selling):
    total = sum(groups.values(), D(0))
    return dict(
        breakdown=groups,
        cost=total,
        per_guest=rounded(total / guests) if guests else None,
        profit=selling - total,
        margin=rounded((selling - total) * 100 / selling) if selling else None,
    )
