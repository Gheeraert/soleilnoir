"""Référencement : URL canoniques, Open Graph, JSON-LD, sitemap.

Les fonctions d'échappement et de normalisation d'URL sont reprises de CIDRE (licence MIT).
"""

from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Iterable
from urllib.parse import urlsplit, urlunsplit

from . import routes
from .config import SiteConfig
from .model import Author, Book, Catalogue, Collection, Domain
from .utils import as_str

_SCRIPT_UNSAFE = {"<": "\\u003c", ">": "\\u003e", "&": "\\u0026", " ": "\\u2028", " ": "\\u2029"}

_AVAILABILITY = {
    "disponible": "https://schema.org/InStock",
    "a_paraitre": "https://schema.org/PreOrder",
    "epuise": "https://schema.org/OutOfStock",
}


def normalize_site_url(value: Any) -> str:
    raw = as_str(value)
    if not raw or any(ch.isspace() for ch in raw):
        return ""
    parsed = urlsplit(raw)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.query or parsed.fragment:
        return ""
    path = re.sub(r"/{2,}", "/", parsed.path).rstrip("/")
    return urlunsplit((parsed.scheme, parsed.netloc, path, "", ""))


def absolute_url(site_url: Any, public_path: str = "") -> str:
    """URL publique absolue, sous-chemin du site préservé (ex. /soleilnoir)."""
    base = normalize_site_url(site_url)
    if not base:
        return ""
    path = (public_path or "").replace("\\", "/").lstrip("/")
    if path in {"", "index.html"}:
        return base + "/"
    if path.endswith("/index.html"):
        path = path[: -len("index.html")]
    return f"{base}/{path}"


def asset_url(cfg: SiteConfig, value: str) -> str:
    v = as_str(value)
    if v.startswith(("http://", "https://")):
        return v
    return absolute_url(cfg.site_url, v) if v else ""


def clean_description(value: Any, limit: int = 180) -> str:
    text = as_str(value)
    if not text:
        return ""
    text = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"[`*_#>|]", " ", text)
    text = html.unescape(re.sub(r"\s+", " ", text)).strip()
    if len(text) <= limit:
        return text
    short = text[: limit - 1].rsplit(" ", 1)[0].rstrip(" ,;:")
    return (short or text[: limit - 1]) + "…"


def json_ld_script(data: dict | list) -> str:
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    for src, rep in _SCRIPT_UNSAFE.items():
        payload = payload.replace(src, rep)
    return f'<script type="application/ld+json">{payload}</script>'


@dataclass
class PageMeta:
    title: str
    description: str = ""
    public_path: str = ""
    og_type: str = "website"
    image: str = ""
    image_alt: str = ""
    json_ld: list[dict] = field(default_factory=list)
    extra_og: list[tuple[str, str]] = field(default_factory=list)
    noindex: bool = False


def head_tags(cfg: SiteConfig, meta: PageMeta) -> str:
    esc = lambda s: html.escape(as_str(s), quote=True)  # noqa: E731
    desc = clean_description(meta.description)
    canonical = absolute_url(cfg.site_url, meta.public_path) if meta.public_path else ""
    tags: list[str] = []
    if cfg.is_draft or meta.noindex:
        tags.append('<meta name="robots" content="noindex, nofollow">')
    if desc:
        tags.append(f'<meta name="description" content="{esc(desc)}">')
    if canonical:
        tags.append(f'<link rel="canonical" href="{esc(canonical)}">')
    locale = {"fr": "fr_FR", "en": "en_GB"}.get(cfg.lang, cfg.lang)
    tags += [
        f'<meta property="og:title" content="{esc(meta.title)}">',
        f'<meta property="og:type" content="{esc(meta.og_type)}">',
        f'<meta property="og:site_name" content="{esc(cfg.site_title)}">',
        f'<meta property="og:locale" content="{esc(locale)}">',
    ]
    if desc:
        tags.append(f'<meta property="og:description" content="{esc(desc)}">')
    if canonical:
        tags.append(f'<meta property="og:url" content="{esc(canonical)}">')
    image = meta.image or asset_url(cfg, cfg.social_image)
    if image:
        tags.append(f'<meta property="og:image" content="{esc(image)}">')
        if meta.image_alt:
            tags.append(f'<meta property="og:image:alt" content="{esc(meta.image_alt)}">')
    for prop, value in meta.extra_og:
        if value:
            tags.append(f'<meta property="{esc(prop)}" content="{esc(value)}">')
    tags.append(f'<meta name="twitter:card" content="{"summary_large_image" if image else "summary"}">')
    tags += [json_ld_script(item) for item in meta.json_ld]
    return "\n  ".join(tags)


# --- JSON-LD ------------------------------------------------------------

def org_id(cfg: SiteConfig) -> str:
    base = absolute_url(cfg.site_url)
    return f"{base}#organisation" if base else ""


def organization_ld(cfg: SiteConfig) -> dict:
    data: dict[str, Any] = {"@context": "https://schema.org", "@type": "Organization", "name": cfg.site_title}
    if org_id(cfg):
        data["@id"] = org_id(cfg)
        data["url"] = absolute_url(cfg.site_url)
    if cfg.contact_email:
        data["email"] = cfg.contact_email
    return data


def website_ld(cfg: SiteConfig) -> dict:
    data: dict[str, Any] = {"@context": "https://schema.org", "@type": "WebSite", "name": cfg.site_title,
                            "inLanguage": cfg.lang}
    if absolute_url(cfg.site_url):
        data["url"] = absolute_url(cfg.site_url)
        data["publisher"] = {"@id": org_id(cfg)}
    return data


def person_ref(cfg: SiteConfig, author: Author) -> dict:
    ref: dict[str, Any] = {"@type": "Person", "name": author.display_name}
    url = absolute_url(cfg.site_url, routes.author(author.slug))
    if url:
        ref["@id"] = url
        ref["url"] = url
    return ref


def person_ld(cfg: SiteConfig, author: Author) -> dict:
    data = {"@context": "https://schema.org", **person_ref(cfg, author),
            "givenName": author.prenom, "familyName": author.nom}
    same = []
    if author.site_web:
        same.append(author.site_web)
    ids = author.identifiers
    if ids.get("idref"):
        same.append(f"https://www.idref.fr/{ids['idref']}")
    if ids.get("orcid"):
        same.append(f"https://orcid.org/{ids['orcid']}")
    if ids.get("isni"):
        same.append(f"https://isni.org/isni/{ids['isni'].replace(' ', '')}")
    if ids.get("wikidata"):
        same.append(f"https://www.wikidata.org/wiki/{ids['wikidata']}")
    if same:
        data["sameAs"] = same
    return data


def book_ld(cfg: SiteConfig, book: Book) -> dict:
    url = absolute_url(cfg.site_url, routes.book(book.slug))
    data: dict[str, Any] = {"@context": "https://schema.org", "@type": "Book", "name": book.titre,
                            "isbn": book.id13, "inLanguage": book.langue}
    if url:
        data["@id"] = url
        data["url"] = url
    if book.sous_titre:
        data["alternativeHeadline"] = book.sous_titre
    desc = clean_description(book.accroche or book.quatrieme_md, 300)
    if desc:
        data["description"] = desc
    by_prop: dict[str, list] = {}
    for c in book.contributions:
        by_prop.setdefault(c.schema_prop, []).append(person_ref(cfg, c.author))
    data.update(by_prop)
    data["publisher"] = {"@id": org_id(cfg)} if org_id(cfg) else {"@type": "Organization", "name": cfg.site_title}
    if book.date_parution:
        data["datePublished"] = book.date_parution.isoformat()
    if book.pages:
        data["numberOfPages"] = book.pages
    if book.cover_file:
        data["image"] = absolute_url(cfg.site_url, routes.cover(book.cover_file)) or None
        if not data["image"]:
            del data["image"]
    if book.mots_cles:
        data["keywords"] = ", ".join(book.mots_cles)
    if book.disciplines:
        data["genre"] = book.disciplines
    if book.collection:
        data["isPartOf"] = {"@type": "BookSeries", "name": book.collection.name}
    examples = []
    for o in book.offers:
        offer: dict[str, Any] = {"@type": "Offer", "url": o.url,
                                 "availability": _AVAILABILITY.get(o.availability, "https://schema.org/InStock"),
                                 "seller": {"@type": "Organization", "name": o.channel_label}}
        if o.price is not None:
            offer["price"] = f"{o.price:.2f}"
            offer["priceCurrency"] = o.currency
        ex: dict[str, Any] = {"@type": "Book", "offers": offer}
        if o.schema_format:
            ex["bookFormat"] = o.schema_format
        if o.isbn:
            ex["isbn"] = o.isbn
        examples.append(ex)
    if examples:
        data["workExample"] = examples
    return data


def breadcrumb_ld(cfg: SiteConfig, items: list[tuple[str, str]]) -> dict | None:
    """items = [(nom, chemin public), ...] ; None si site_url absent."""
    if not normalize_site_url(cfg.site_url):
        return None
    return {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": name, "item": absolute_url(cfg.site_url, path)}
            for i, (name, path) in enumerate(items, start=1)
        ],
    }


def collection_page_ld(cfg: SiteConfig, name: str, path: str, books: Iterable[Book]) -> dict:
    data: dict[str, Any] = {"@context": "https://schema.org", "@type": "CollectionPage", "name": name}
    url = absolute_url(cfg.site_url, path)
    if url:
        data["url"] = url
        data["mainEntity"] = {
            "@type": "ItemList",
            "itemListElement": [
                {"@type": "ListItem", "position": i, "url": absolute_url(cfg.site_url, routes.book(b.slug))}
                for i, b in enumerate(books, start=1)
            ],
        }
    return data


def sitemap_xml(cfg: SiteConfig, entries: Iterable[tuple[str, date | None]]) -> str:
    rows = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for path, lastmod in sorted(set(entries), key=lambda e: e[0]):
        loc = absolute_url(cfg.site_url, path)
        if not loc:
            continue
        lm = f"<lastmod>{lastmod.isoformat()}</lastmod>" if lastmod else ""
        rows.append(f"  <url><loc>{html.escape(loc)}</loc>{lm}</url>")
    rows.append("</urlset>")
    return "\n".join(rows) + "\n"


def robots_snippet(cfg: SiteConfig) -> str:
    """Ligne à ajouter au robots.txt de la racine du domaine (le nôtre n'y est pas lu)."""
    sm = absolute_url(cfg.site_url, "sitemap.xml")
    return f"Sitemap: {sm}\n" if sm else ""
