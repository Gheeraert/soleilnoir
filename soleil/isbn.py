"""ISBN, ASIN et liens de vente."""

from __future__ import annotations

import re
from typing import Optional
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .utils import as_str

AMAZON_DOMAINS = {
    "amazon_fr": "www.amazon.fr",
    "amazon_com": "www.amazon.com",
    "amazon_de": "www.amazon.de",
    "amazon_uk": "www.amazon.co.uk",
    "amazon_it": "www.amazon.it",
    "amazon_es": "www.amazon.es",
    "amazon_ca": "www.amazon.ca",
    "amazon_be": "www.amazon.com.be",
}

CHANNEL_LABELS = {
    "amazon_fr": "Amazon.fr",
    "amazon_com": "Amazon.com",
    "amazon_de": "Amazon.de",
    "amazon_uk": "Amazon.co.uk",
    "amazon_it": "Amazon.it",
    "amazon_es": "Amazon.es",
    "amazon_ca": "Amazon.ca",
    "amazon_be": "Amazon.com.be",
    "bod": "BoD",
    "librairie": "Librairie",
}

_ASIN_RE = re.compile(r"^[A-Z0-9]{10}$")
_DP_RE = re.compile(r"/(?:dp|gp/product)/([A-Z0-9]{10})", re.I)


def clean_isbn(v) -> str:
    s = as_str(v)
    if "e+" in s.lower():
        try:
            s = str(int(float(s)))
        except ValueError:
            pass
    return re.sub(r"[^0-9Xx]", "", s).upper()


def is_valid_isbn13(isbn: str) -> bool:
    if not re.fullmatch(r"97[89]\d{10}", isbn or ""):
        return False
    total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(isbn[:12]))
    return (10 - total % 10) % 10 == int(isbn[12])


def isbn13_to_isbn10(isbn13: str) -> Optional[str]:
    """Seuls les ISBN en 978 ont un équivalent ISBN-10 (utilisé par Amazon comme ASIN)."""
    if not is_valid_isbn13(isbn13) or not isbn13.startswith("978"):
        return None
    core = isbn13[3:12]
    total = sum(int(d) * (10 - i) for i, d in enumerate(core))
    check = (11 - total % 11) % 11
    return core + ("X" if check == 10 else str(check))


def format_isbn13(isbn13: str) -> str:
    """Affichage de l'ISBN. Les tirets officiels dépendent des plages attribuées par
    l'agence ISBN : sans cette table, on affiche les 13 chiffres d'un seul tenant."""
    return isbn13


def is_valid_asin(asin: str) -> bool:
    return bool(_ASIN_RE.fullmatch(asin or ""))


def asin_from_url(url: str) -> str:
    m = _DP_RE.search(url or "")
    return m.group(1).upper() if m else ""


def is_amazon_url(url: str) -> bool:
    host = urlsplit(url or "").netloc.lower()
    return host.startswith("www.amazon.") or host.startswith("amazon.") or host == "amzn.to"


def add_query_param(url: str, key: str, value: str) -> str:
    parts = urlsplit(url)
    query = [(k, v) for k, v in parse_qsl(parts.query) if k != key]
    query.append((key, value))
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def offer_url(channel: str, url: str = "", asin: str = "", isbn13: str = "", amazon_tag: str = "") -> str:
    """URL d'achat propre.

    Pour Amazon : on reconstruit toujours un lien canonique /dp/ASIN (sans les
    paramètres de recherche qui suivent un copier-coller), puis on ajoute
    l'identifiant Partenaires si fourni.
    """
    channel = as_str(channel).lower()
    url = as_str(url)
    if channel in AMAZON_DOMAINS or is_amazon_url(url):
        asin = as_str(asin).upper() or asin_from_url(url) or (isbn13_to_isbn10(isbn13) or "")
        host = AMAZON_DOMAINS.get(channel) or urlsplit(url).netloc or "www.amazon.fr"
        if asin:
            url = f"https://{host}/dp/{asin}"
        if url and amazon_tag:
            url = add_query_param(url, "tag", amazon_tag)
        return url
    return url
