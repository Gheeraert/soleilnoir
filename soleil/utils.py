"""Fonctions utilitaires (en partie reprises de CIDRE, licence MIT)."""

from __future__ import annotations

import math
import re
import unicodedata
from datetime import date, datetime
from typing import Any, Optional

import markdown as _markdown

MOIS = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]


def is_na(v: Any) -> bool:
    if v is None:
        return True
    if isinstance(v, float) and math.isnan(v):
        return True
    return False


def as_str(v: Any) -> str:
    """Valeur de cellule -> chaîne propre (les entiers Excel perdent leur « .0 »)."""
    if is_na(v):
        return ""
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    return str(v).replace(" ", " ").strip()


def norm_bool(v: Any, default: bool = False) -> bool:
    if is_na(v) or as_str(v) == "":
        return default
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return int(v) == 1
    return as_str(v).lower() in {"1", "true", "vrai", "oui", "x", "yes", "y"}


def to_float(v: Any) -> Optional[float]:
    if is_na(v):
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    s = as_str(v).replace("€", "").replace(" ", "").replace(" ", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def to_int(v: Any) -> Optional[int]:
    f = to_float(v)
    return int(round(f)) if f is not None else None


def slugify(s: str, max_len: int = 80) -> str:
    s = (s or "").strip().lower()
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.replace("œ", "oe").replace("æ", "ae")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    s = re.sub(r"-{2,}", "-", s)
    return s[:max_len].rstrip("-") if s else "item"


def split_list(v: Any) -> list[str]:
    """« a ; b, c » -> ['a', 'b', 'c']."""
    return [p.strip() for p in re.split(r"[;,]", as_str(v)) if p.strip()]


def parse_date(v: Any) -> Optional[date]:
    if is_na(v):
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    s = as_str(v)
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m", "%m/%Y", "%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def fmt_date(d: Optional[date], precision: str = "day") -> str:
    if d is None:
        return ""
    if precision == "year":
        return str(d.year)
    if precision == "month":
        return f"{MOIS[d.month - 1]} {d.year}"
    return f"{d.day}{'er' if d.day == 1 else ''} {MOIS[d.month - 1]} {d.year}"


def fmt_price(value: Optional[float], currency: str = "EUR") -> str:
    if value is None:
        return ""
    txt = f"{value:,.2f}".replace(",", " ").replace(".", ",")
    if txt.endswith(",00"):
        txt = txt[:-3]
    symbol = {"EUR": "€", "USD": "$", "GBP": "£", "CHF": "CHF"}.get(currency.upper(), currency)
    return f"{txt} {symbol}"


def md_to_html(text: Any) -> str:
    """Markdown de confiance (rédigé par l'éditeur dans le classeur) -> HTML."""
    src = as_str(text)
    if not src:
        return ""
    return _markdown.markdown(src, extensions=["extra", "sane_lists"], output_format="html")


def ensure_unique_slug(slug: str, used: set[str]) -> str:
    base, candidate, n = slug, slug, 2
    while candidate in used:
        candidate = f"{base}-{n}"
        n += 1
    used.add(candidate)
    return candidate
