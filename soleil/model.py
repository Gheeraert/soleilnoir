"""Modèle éditorial construit à partir du classeur, avec contrôles."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Optional

from .config import SiteConfig, load_config
from .isbn import (AMAZON_DOMAINS, CHANNEL_LABELS, asin_from_url, clean_isbn, is_amazon_url,
                   is_valid_asin, is_valid_isbn13, offer_url)
from .utils import (as_str, norm_bool, parse_date, slugify, split_list,
                    to_float, to_int)
from .validation import Report
from .workbook import Workbook

ROLES = {
    "auteur": ("Auteur", "author"),
    "editeur": ("Édition établie par", "editor"),
    "éditeur": ("Édition établie par", "editor"),
    "directeur": ("Sous la direction de", "editor"),
    "traducteur": ("Traduction de", "translator"),
    "prefacier": ("Préface de", "contributor"),
    "préfacier": ("Préface de", "contributor"),
    "illustrateur": ("Illustrations de", "illustrator"),
}

STATUTS = {"disponible", "a_paraitre", "epuise"}

FORMATS = {
    "broche": ("Broché", "https://schema.org/Paperback"),
    "broché": ("Broché", "https://schema.org/Paperback"),
    "relie": ("Relié", "https://schema.org/Hardcover"),
    "relié": ("Relié", "https://schema.org/Hardcover"),
    "ebook": ("Numérique", "https://schema.org/EBook"),
    "kindle": ("Kindle", "https://schema.org/EBook"),
    "numerique": ("Numérique", "https://schema.org/EBook"),
    "numérique": ("Numérique", "https://schema.org/EBook"),
}


@dataclass
class Domain:
    id: str
    name: str
    slug: str
    accroche: str = ""
    description_md: str = ""
    image: str = ""
    order: int = 0
    collections: list["Collection"] = field(default_factory=list)
    books: list["Book"] = field(default_factory=list)


@dataclass
class Collection:
    id: str
    name: str
    slug: str
    domain_id: str
    description_md: str = ""
    order: int = 0
    books: list["Book"] = field(default_factory=list)


@dataclass
class Author:
    id: str
    nom: str
    prenom: str
    slug: str
    bio_md: str = ""
    photo: str = ""
    site_web: str = ""
    identifiers: dict[str, str] = field(default_factory=dict)
    contributions: list[tuple["Book", str]] = field(default_factory=list)

    @property
    def display_name(self) -> str:
        return f"{self.prenom} {self.nom}".strip()

    @property
    def sort_key(self) -> str:
        return slugify(f"{self.nom} {self.prenom}")


@dataclass
class Contribution:
    author: Author
    role: str
    order: int

    @property
    def role_label(self) -> str:
        return ROLES.get(self.role, (self.role.capitalize(), "contributor"))[0]

    @property
    def schema_prop(self) -> str:
        return ROLES.get(self.role, ("", "contributor"))[1]


@dataclass
class Offer:
    channel: str
    format_key: str
    url: str
    price: Optional[float]
    currency: str
    isbn: str
    asin: str
    availability: str
    order: int

    @property
    def channel_label(self) -> str:
        return CHANNEL_LABELS.get(self.channel, self.channel.replace("_", " ").title())

    @property
    def format_label(self) -> str:
        return FORMATS.get(self.format_key, (self.format_key.capitalize(), ""))[0]

    @property
    def schema_format(self) -> str:
        return FORMATS.get(self.format_key, ("", ""))[1]

    @property
    def is_amazon(self) -> bool:
        return self.channel in AMAZON_DOMAINS or is_amazon_url(self.url)


@dataclass
class Press:
    source: str
    date: Optional[date]
    extrait: str
    url: str


@dataclass
class Book:
    id13: str
    slug: str
    titre: str
    sous_titre: str = ""
    domain_id: str = ""
    collection_id: str = ""
    numero_collection: str = ""
    date_parution: Optional[date] = None
    statut: str = "disponible"
    langue: str = "fr"
    pages: Optional[int] = None
    format_mm: str = ""
    accroche: str = ""
    quatrieme_md: str = ""
    table_md: str = ""
    extrait_pdf: str = ""
    extrait_md: str = ""
    mots_cles: list[str] = field(default_factory=list)
    disciplines: list[str] = field(default_factory=list)
    featured: bool = False
    ordre_accueil: int = 999
    cover_file: str = ""
    cover_alt: str = ""
    row: int = 0
    contributions: list[Contribution] = field(default_factory=list)
    offers: list[Offer] = field(default_factory=list)
    press: list[Press] = field(default_factory=list)
    domain: Optional[Domain] = None
    collection: Optional[Collection] = None

    @property
    def authors(self) -> list[Contribution]:
        return [c for c in self.contributions if c.role == "auteur"]

    @property
    def credit_line(self) -> str:
        """« Théophile Gautier » ou « Édition établie par X »."""
        main = self.authors
        if main:
            return ", ".join(c.author.display_name for c in main)
        return "; ".join(f"{c.role_label} {c.author.display_name}" for c in self.contributions)

    @property
    def secondary_contributions(self) -> list[Contribution]:
        return [c for c in self.contributions if c.role != "auteur"] if self.authors else []

    @property
    def display_cover_alt(self) -> str:
        if self.cover_alt:
            return self.cover_alt
        de = "d’" if self.titre[:1].lower() in "aeiouyàâéèêëîïôöûüœ" else "de "
        return f"Couverture {de}{self.titre}"

    @property
    def year(self) -> str:
        return str(self.date_parution.year) if self.date_parution else ""


@dataclass
class Page:
    slug: str
    title: str
    nav_label: str
    nav_order: int
    content_md: str
    in_footer: bool


@dataclass
class Actu:
    titre: str
    texte_md: str
    date: Optional[date]
    id13: str
    lien: str
    image: str = ""
    book: Optional[Book] = None


@dataclass
class Catalogue:
    config: SiteConfig
    domains: list[Domain]
    collections: list[Collection]
    books: list[Book]
    authors: list[Author]
    pages: list[Page]
    actus: list[Actu]

    def book_by_id(self, id13: str) -> Optional[Book]:
        return next((b for b in self.books if b.id13 == id13), None)


def _key(v: Any) -> str:
    return slugify(as_str(v)) if as_str(v) else ""


def build_catalogue(wb: Workbook, report: Report | None = None) -> tuple[Catalogue, Report]:
    report = report or Report()
    for sheet in wb.missing:
        if sheet in {"CONFIG", "LIVRES", "DOMAINES"}:
            report.block("SHEET_MISSING", sheet, None, f"Onglet obligatoire absent : {sheet}.")
        elif sheet not in {"PRESSE", "ACTUS"}:
            report.warn("SHEET_MISSING", sheet, None, f"Onglet absent : {sheet}.")

    cfg = load_config(wb.rows("CONFIG"))
    if not cfg.site_url:
        report.warn("SITE_URL_MISSING", "CONFIG", None,
                    "site_url est vide : pas d'URL canoniques ni de sitemap.")
    if cfg.amazon_tag and not cfg.amazon_tag.endswith(("-21", "-20")):
        report.warn("AMAZON_TAG_SUSPECT", "CONFIG", None,
                    f"Identifiant Partenaires inhabituel : {cfg.amazon_tag}.")

    # Domaines
    domains: dict[str, Domain] = {}
    used: set[str] = set()
    for r in wb.rows("DOMAINES"):
        did = _key(r.get("domaine_id"))
        if not did:
            report.block("DOMAIN_ID_MISSING", "DOMAINES", r["_row"], "domaine_id vide.")
            continue
        if did in domains:
            report.block("DOMAIN_DUPLICATE", "DOMAINES", r["_row"], f"Domaine en double : {did}.")
            continue
        slug = _key(r.get("slug")) or did
        used.add(slug)
        domains[did] = Domain(
            id=did, name=as_str(r.get("name")) or did, slug=slug,
            accroche=as_str(r.get("accroche")), description_md=as_str(r.get("description_md")),
            image=as_str(r.get("image")), order=to_int(r.get("order")) or 0,
        )

    # Collections
    collections: dict[str, Collection] = {}
    col_slugs: set[str] = set()
    for r in wb.rows("COLLECTIONS"):
        if not norm_bool(r.get("is_active"), default=True):
            continue
        cid = _key(r.get("collection_id"))
        if not cid:
            report.block("COLLECTION_ID_MISSING", "COLLECTIONS", r["_row"], "collection_id vide.")
            continue
        did = _key(r.get("domaine_id"))
        if did not in domains:
            report.block("COLLECTION_DOMAIN_UNKNOWN", "COLLECTIONS", r["_row"],
                         f"Domaine inconnu pour la collection {cid} : « {as_str(r.get('domaine_id'))} ».")
            continue
        slug = _key(r.get("slug")) or cid
        if slug in col_slugs:
            report.block("COLLECTION_SLUG_DUPLICATE", "COLLECTIONS", r["_row"], f"Slug en double : {slug}.")
            continue
        col_slugs.add(slug)
        col = Collection(id=cid, name=as_str(r.get("name")) or cid, slug=slug, domain_id=did,
                         description_md=as_str(r.get("description_md")), order=to_int(r.get("order")) or 0)
        collections[cid] = col
        domains[did].collections.append(col)

    # Livres
    books: dict[str, Book] = {}
    book_slugs: set[str] = set()
    for r in wb.rows("LIVRES"):
        row = r["_row"]
        if not norm_bool(r.get("active_site"), default=True):
            continue
        id13 = clean_isbn(r.get("id13"))
        titre = as_str(r.get("titre"))
        if not titre:
            report.block("BOOK_TITLE_MISSING", "LIVRES", row, "Titre vide.")
            continue
        if not id13:
            report.block("BOOK_ID_MISSING", "LIVRES", row, f"« {titre} » n'a pas d'identifiant id13 (ISBN-13).")
            continue
        if not is_valid_isbn13(id13):
            report.block("BOOK_ISBN_INVALID", "LIVRES", row, f"ISBN-13 invalide pour « {titre} » : {id13}.")
            continue
        if id13 in books:
            report.block("BOOK_DUPLICATE", "LIVRES", row, f"ISBN en double : {id13}.")
            continue
        slug = _key(r.get("slug")) or slugify(titre, max_len=60)
        if slug in book_slugs:
            report.block("BOOK_SLUG_DUPLICATE", "LIVRES", row,
                         f"Slug en double : {slug}. Renseignez la colonne slug.")
            continue
        book_slugs.add(slug)
        did = _key(r.get("domaine_id"))
        cid = _key(r.get("collection_id"))
        if did not in domains:
            report.block("BOOK_DOMAIN_UNKNOWN", "LIVRES", row,
                         f"Domaine inconnu pour « {titre} » : « {as_str(r.get('domaine_id'))} ».")
            continue
        collection = None
        if cid:
            collection = collections.get(cid)
            if collection is None:
                report.warn("BOOK_COLLECTION_UNKNOWN", "LIVRES", row,
                            f"Collection inconnue ou inactive pour « {titre} » : {cid}.")
            elif collection.domain_id != did:
                report.warn("BOOK_COLLECTION_OTHER_DOMAIN", "LIVRES", row,
                            f"« {titre} » : la collection {cid} appartient à un autre domaine.")
        statut = _key(r.get("statut")).replace("-", "_") or "disponible"
        if statut not in STATUTS:
            report.warn("BOOK_STATUS_UNKNOWN", "LIVRES", row,
                        f"Statut inconnu pour « {titre} » : {statut} (attendu : {', '.join(sorted(STATUTS))}).")
        book = Book(
            id13=id13, slug=slug, titre=titre, sous_titre=as_str(r.get("sous_titre")),
            domain_id=did, collection_id=cid if collection else "",
            numero_collection=as_str(r.get("numero_collection")),
            date_parution=parse_date(r.get("date_parution")), statut=statut,
            langue=as_str(r.get("langue")) or "fr", pages=to_int(r.get("pages")),
            format_mm=as_str(r.get("format_mm")), accroche=as_str(r.get("accroche")),
            quatrieme_md=as_str(r.get("quatrieme_md")), table_md=as_str(r.get("table_md")),
            extrait_pdf=as_str(r.get("extrait_pdf")), extrait_md=as_str(r.get("extrait_md")),
            mots_cles=split_list(r.get("mots_cles")), disciplines=split_list(r.get("disciplines")),
            featured=norm_bool(r.get("featured")), ordre_accueil=to_int(r.get("ordre_accueil")) or 999,
            cover_file=as_str(r.get("cover_file")), cover_alt=as_str(r.get("cover_alt")), row=row,
            domain=domains[did], collection=collection,
        )
        if not book.cover_file:
            report.warn("BOOK_COVER_MISSING", "LIVRES", row, f"« {titre} » n'a pas de couverture.")
        if not book.quatrieme_md:
            report.warn("BOOK_BLURB_MISSING", "LIVRES", row, f"« {titre} » n'a pas de quatrième de couverture.")
        books[id13] = book
        domains[did].books.append(book)
        if collection:
            collection.books.append(book)

    # Auteurs
    authors: dict[str, Author] = {}
    author_slugs: set[str] = set()
    for r in wb.rows("AUTEURS"):
        aid = _key(r.get("auteur_id"))
        nom = as_str(r.get("nom"))
        if not aid or not nom:
            report.block("AUTHOR_INVALID", "AUTEURS", r["_row"], "auteur_id et nom sont obligatoires.")
            continue
        if aid in authors:
            report.block("AUTHOR_DUPLICATE", "AUTEURS", r["_row"], f"Auteur en double : {aid}.")
            continue
        prenom = as_str(r.get("prenom"))
        slug = _key(r.get("slug")) or slugify(f"{prenom} {nom}")
        if slug in author_slugs:
            report.block("AUTHOR_SLUG_DUPLICATE", "AUTEURS", r["_row"], f"Slug en double : {slug}.")
            continue
        author_slugs.add(slug)
        ids = {k: as_str(r.get(k)) for k in ("idref", "orcid", "isni", "wikidata") if as_str(r.get(k))}
        authors[aid] = Author(id=aid, nom=nom, prenom=prenom, slug=slug, bio_md=as_str(r.get("bio_md")),
                              photo=as_str(r.get("photo")), site_web=as_str(r.get("site_web")),
                              identifiers=ids)

    # Contributions
    for r in wb.rows("CONTRIBUTIONS"):
        id13 = clean_isbn(r.get("id13"))
        aid = _key(r.get("auteur_id"))
        book = books.get(id13)
        author = authors.get(aid)
        if book is None:
            report.warn("CONTRIB_BOOK_UNKNOWN", "CONTRIBUTIONS", r["_row"],
                        f"Livre inconnu ou inactif : {id13}.")
            continue
        if author is None:
            report.block("CONTRIB_AUTHOR_UNKNOWN", "CONTRIBUTIONS", r["_row"], f"Auteur inconnu : {aid}.")
            continue
        role = slugify(as_str(r.get("role")) or "auteur").replace("-", "_")
        role = {"editeur_scientifique": "editeur", "edition": "editeur", "traduction": "traducteur",
                "preface": "prefacier", "direction": "directeur"}.get(role, role)
        c = Contribution(author=author, role=role, order=to_int(r.get("ordre")) or 0)
        book.contributions.append(c)
        author.contributions.append((book, role))
    for b in books.values():
        b.contributions.sort(key=lambda c: c.order)
        if not b.contributions:
            report.warn("BOOK_NO_AUTHOR", "LIVRES", b.row, f"« {b.titre} » n'a aucun auteur (onglet CONTRIBUTIONS).")

    # Offres
    order = cfg.channel_order
    for r in wb.rows("OFFRES"):
        row = r["_row"]
        if not norm_bool(r.get("actif"), default=True):
            continue
        id13 = clean_isbn(r.get("id13"))
        book = books.get(id13)
        if book is None:
            report.warn("OFFER_BOOK_UNKNOWN", "OFFRES", row, f"Livre inconnu ou inactif : {id13}.")
            continue
        channel = as_str(r.get("canal")).lower()
        raw_url = as_str(r.get("url"))
        asin = as_str(r.get("asin")).upper() or asin_from_url(raw_url)
        if asin and not is_valid_asin(asin):
            report.warn("OFFER_ASIN_INVALID", "OFFRES", row, f"ASIN invalide : {asin}.")
            asin = ""
        isbn_fmt = clean_isbn(r.get("isbn_format"))
        if isbn_fmt and not is_valid_isbn13(isbn_fmt):
            report.warn("OFFER_ISBN_INVALID", "OFFRES", row, f"isbn_format invalide : {isbn_fmt}.")
            isbn_fmt = ""
        url = offer_url(channel, raw_url, asin, isbn_fmt or id13,
                        cfg.amazon_tag if channel in AMAZON_DOMAINS or is_amazon_url(raw_url) else "")
        if not url:
            report.warn("OFFER_URL_MISSING", "OFFRES", row, f"Offre {channel} sans lien pour « {book.titre} ».")
            continue
        if raw_url and channel in AMAZON_DOMAINS and not is_amazon_url(raw_url):
            report.warn("OFFER_URL_NOT_AMAZON", "OFFRES", row, f"Canal {channel} mais lien hors Amazon : {raw_url}.")
        price = to_float(r.get("prix"))
        if as_str(r.get("prix")) and price is None:
            report.warn("OFFER_PRICE_INVALID", "OFFRES", row, f"Prix illisible : {as_str(r.get('prix'))}.")
        fmt = _key(r.get("format")) or "broche"
        book.offers.append(Offer(
            channel=channel, format_key=fmt, url=url, price=price,
            currency=(as_str(r.get("devise")) or "EUR").upper(), isbn=isbn_fmt or (id13 if fmt in {"broche", "relie"} else ""),
            asin=asin, availability=_key(r.get("disponibilite")) or book.statut,
            order=order.index(channel) if channel in order else len(order),
        ))
    for b in books.values():
        b.offers.sort(key=lambda o: (o.order, o.format_key))
        if b.statut == "disponible" and not b.offers:
            report.warn("BOOK_NO_OFFER", "LIVRES", b.row, f"« {b.titre} » est disponible mais n'a aucune offre active.")

    # Presse
    for r in wb.rows("PRESSE"):
        b = books.get(clean_isbn(r.get("id13")))
        if b is None:
            report.warn("PRESS_BOOK_UNKNOWN", "PRESSE", r["_row"], "Livre inconnu.")
            continue
        b.press.append(Press(source=as_str(r.get("source")), date=parse_date(r.get("date")),
                             extrait=as_str(r.get("extrait")), url=as_str(r.get("url"))))

    # Pages
    pages: list[Page] = []
    page_slugs: set[str] = set()
    reserved = {"index", "catalogue", "auteurs", "actualites", "404", "fictions", "etudes", "livres", "collections"}
    reserved |= {d.slug for d in domains.values()}
    for r in wb.rows("PAGES"):
        if not norm_bool(r.get("is_published"), default=True):
            continue
        slug = _key(r.get("slug"))
        if not slug:
            report.block("PAGE_SLUG_MISSING", "PAGES", r["_row"], "Page sans slug.")
            continue
        if slug in reserved or slug in page_slugs:
            report.block("PAGE_SLUG_RESERVED", "PAGES", r["_row"], f"Slug réservé ou en double : {slug}.")
            continue
        page_slugs.add(slug)
        pages.append(Page(slug=slug, title=as_str(r.get("title")) or slug,
                          nav_label=as_str(r.get("nav_label")), nav_order=to_int(r.get("nav_order")) or 0,
                          content_md=as_str(r.get("content_md")), in_footer=norm_bool(r.get("in_footer"))))

    actus: list[Actu] = []
    for r in wb.rows("ACTUS"):
        if not norm_bool(r.get("is_active"), default=True):
            continue
        id13 = clean_isbn(r.get("id13"))
        actus.append(Actu(titre=as_str(r.get("titre")), texte_md=as_str(r.get("texte_md")),
                          date=parse_date(r.get("date")), id13=id13, lien=as_str(r.get("lien")),
                          image=as_str(r.get("image")), book=books.get(id13)))
    actus.sort(key=lambda a: a.date or date.min, reverse=True)

    def book_sort(b: Book):
        return (b.date_parution or date.min, b.titre)

    for d in domains.values():
        d.books.sort(key=book_sort, reverse=True)
        d.collections.sort(key=lambda c: (c.order, c.name))
    for c in collections.values():
        c.books.sort(key=lambda b: (b.numero_collection.zfill(6), b.titre))
    author_list = [a for a in authors.values() if a.contributions]
    for a in authors.values():
        if not a.contributions:
            report.add("info", "AUTHOR_UNUSED", "AUTEURS", None, f"{a.display_name} n'est lié à aucun livre publié.")
    author_list.sort(key=lambda a: a.sort_key)

    cat = Catalogue(
        config=cfg,
        domains=sorted(domains.values(), key=lambda d: (d.order, d.name)),
        collections=sorted(collections.values(), key=lambda c: (c.order, c.name)),
        books=sorted(books.values(), key=book_sort, reverse=True),
        authors=author_list,
        pages=sorted(pages, key=lambda p: (p.nav_order, p.title)),
        actus=actus,
    )
    return cat, report
