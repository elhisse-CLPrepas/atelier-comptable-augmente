"""Contrat monétaire MAD : chaînes explicites et centimes entiers exacts."""
import re
from decimal import Decimal

MAX_MINOR = 2**53 - 1


def minor(value: int, *, positive: bool = False) -> int:
    if type(value) is not int or not (1 if positive else 0) <= value <= MAX_MINOR:
        raise ValueError("Centimes entiers hors limites ou type invalide")
    return value


def parse_money(value: str | None, currency: str = "MAD") -> int | None:
    if currency != "MAD":
        raise ValueError("Devise attendue : MAD")
    if value is None:
        return None
    if type(value) is not str or len(value) > 64:
        raise ValueError("Une chaîne monétaire explicite est requise")
    # Les séparateurs de milliers sont des espaces uniformes par groupes de trois.
    pattern = r"(?:0|[1-9][0-9]*|[1-9][0-9]{0,2}(?P<s>[ \u00a0\u202f])[0-9]{3}(?:(?P=s)[0-9]{3})*)(?:[,.][0-9]{1,2})?"
    if not re.fullmatch(pattern, value):
        raise ValueError("Montant ambigu ou précision invalide")
    normalized = re.sub(r"[ \u00a0\u202f]", "", value).replace(",", ".")
    return minor(int(Decimal(normalized) * 100))


def format_mad(value: int) -> str:
    minor(value)
    return f"{value // 100:,}".replace(",", " ") + f",{value % 100:02d} MAD"


def total(values) -> int:
    return minor(sum(minor(v) for v in values))
