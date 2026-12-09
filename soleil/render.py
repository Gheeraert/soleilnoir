"""Rendu des pages par gabarits Jinja2."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from jinja2 import Environment, PackageLoader, StrictUndefined, select_autoescape
from markupsafe import Markup

from . import routes, seo
from .model import Catalogue
from .utils import fmt_date, fmt_price, md_to_html
from .isbn import format_isbn13


def _md(text: Any, **values: str) -> Markup:
    src = str(text or "")
    for key, val in values.items():
        src = src.replace("{" + key + "}", val)
    return Markup(md_to_html(src))


def make_env() -> Environment:
    env = Environment(
        loader=PackageLoader("soleil", "templates"),
        autoescape=select_autoescape(["html", "xml"]),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters["md"] = _md
    env.filters["date_fr"] = lambda d, p="day": fmt_date(d, p)
    env.filters["price"] = lambda v, c="EUR": fmt_price(v, c)
    env.filters["isbn"] = format_isbn13
    return env


@dataclass
class NavItem:
    label: str
    path: str
    key: str


class Renderer:
    def __init__(self, cat: Catalogue, out_dir: Path):
        self.cat = cat
        self.cfg = cat.config
        self.out_dir = out_dir
        self.env = make_env()
        self.written: list[tuple[str, Any]] = []   # (chemin public, lastmod) pour le sitemap
        self.nav = self._nav()
        self.footer_pages = [p for p in cat.pages if p.in_footer]

    def _nav(self) -> list[NavItem]:
        items = [NavItem(d.name, routes.domain(d.slug), f"domain:{d.id}") for d in self.cat.domains]
        items.append(NavItem("Catalogue", routes.catalogue(), "catalogue"))
        if self.cat.authors:
            items.append(NavItem("Auteurs", routes.authors_index(), "auteurs"))
        items += [NavItem(p.nav_label, routes.page(p.slug), f"page:{p.slug}") for p in self.cat.pages if p.nav_label]
        return items

    def render(self, template: str, public_path: str, meta: seo.PageMeta, active: str = "",
               absolute_links: bool = False, sitemap: bool = True, lastmod=None, **ctx: Any) -> None:
        cfg = self.cfg

        def url(to_path: str) -> str:
            if absolute_links:
                return f"{cfg.base_path}/{to_path}"
            return routes.href(public_path, to_path)

        html = self.env.get_template(template).render(
            cfg=cfg, cat=self.cat, nav=self.nav, footer_pages=self.footer_pages, active=active,
            url=url, routes=routes, head=Markup(seo.head_tags(cfg, meta)), meta=meta,
            md_values={"manuscrits_email": cfg.manuscrits_email, "contact_email": cfg.contact_email,
                       "site_title": cfg.site_title, "editeur_nom": cfg.editeur_nom,
                       "editeur_ville": cfg.editeur_ville, "hebergeur": cfg.hebergeur,
                       "site_url": cfg.site_url},
            is_home=(public_path == routes.home()),
            **ctx,
        )
        target = self.out_dir / public_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8")
        if sitemap:
            self.written.append((public_path, lastmod))

    # ------------------------------------------------------------------
    def build_all(self) -> None:
        cat, cfg = self.cat, self.cfg
        home_title = f"{cfg.site_title} — {cfg.baseline}" if cfg.baseline else cfg.site_title

        featured = sorted([b for b in cat.books if b.featured], key=lambda b: b.ordre_accueil)
        if len(featured) < cfg.home_featured_count:
            featured += [b for b in cat.books if b not in featured][: cfg.home_featured_count - len(featured)]
        featured = featured[: cfg.home_featured_count]
        home_ld = [seo.organization_ld(cfg), seo.website_ld(cfg)]
        verification = cfg.google_site_verification if not cfg.google_site_verification.endswith(".html") else ""
        self.render("index.html", routes.home(),
                    seo.PageMeta(home_title, cfg.site_description, routes.home(), json_ld=home_ld),
                    active="home", featured=featured, actus=cat.actus[:3], google_verification=verification)

        for d in cat.domains:
            path = routes.domain(d.slug)
            ld = [seo.collection_page_ld(cfg, d.name, path, d.books)]
            bc = seo.breadcrumb_ld(cfg, [(cfg.site_title, routes.home()), (d.name, path)])
            if bc:
                ld.append(bc)
            self.render("domain.html", path,
                        seo.PageMeta(f"{d.name} — {cfg.site_title}", d.accroche or d.description_md, path,
                                     image=seo.asset_url(cfg, d.image), json_ld=ld),
                        active=f"domain:{d.id}", domain=d)

        for c in cat.collections:
            path = routes.collection(c.slug)
            dom = next(d for d in cat.domains if d.id == c.domain_id)
            ld = [seo.collection_page_ld(cfg, c.name, path, c.books)]
            bc = seo.breadcrumb_ld(cfg, [(cfg.site_title, routes.home()), (dom.name, routes.domain(dom.slug)),
                                         (c.name, path)])
            if bc:
                ld.append(bc)
            self.render("collection.html", path,
                        seo.PageMeta(f"{c.name} — {cfg.site_title}", c.description_md, path, json_ld=ld),
                        active=f"domain:{dom.id}", collection=c, domain=dom)

        for b in cat.books:
            path = routes.book(b.slug)
            ld = [seo.book_ld(cfg, b)]
            crumbs = [(cfg.site_title, routes.home())]
            if b.domain:
                crumbs.append((b.domain.name, routes.domain(b.domain.slug)))
            if b.collection:
                crumbs.append((b.collection.name, routes.collection(b.collection.slug)))
            crumbs.append((b.titre, path))
            bc = seo.breadcrumb_ld(cfg, crumbs)
            if bc:
                ld.append(bc)
            og = [("book:isbn", b.id13),
                  ("book:release_date", b.date_parution.isoformat() if b.date_parution else "")]
            og += [("book:author", seo.absolute_url(cfg.site_url, routes.author(c.author.slug))) for c in b.authors]
            same_author = []
            for c in b.authors:
                for other, _role in c.author.contributions:
                    if other is not b and other not in same_author:
                        same_author.append(other)
            same_collection = [o for o in (b.collection.books if b.collection else []) if o is not b
                               and o not in same_author]
            title = f"{b.titre} — {b.credit_line}" if b.credit_line else b.titre
            self.render("book.html", path,
                        seo.PageMeta(title, b.accroche or b.quatrieme_md, path, og_type="book",
                                     image=seo.absolute_url(cfg.site_url, routes.cover(b.cover_file)) if b.cover_file else "",
                                     image_alt=b.display_cover_alt, json_ld=ld, extra_og=og),
                        active=f"domain:{b.domain_id}", book=b, same_author=same_author[:4],
                        same_collection=same_collection[:4], lastmod=b.date_parution)

        if cat.authors:
            self.render("authors.html", routes.authors_index(),
                        seo.PageMeta(f"Auteurs — {cfg.site_title}", f"Les auteurs publiés par {cfg.site_title}.",
                                     routes.authors_index()), active="auteurs")
        for a in cat.authors:
            path = routes.author(a.slug)
            self.render("author.html", path,
                        seo.PageMeta(f"{a.display_name} — {cfg.site_title}", a.bio_md, path, og_type="profile",
                                     image=seo.asset_url(cfg, a.photo), json_ld=[seo.person_ld(cfg, a)]),
                        active="auteurs", author=a)

        disciplines = sorted({d for b in cat.books for d in b.disciplines}, key=str.lower)
        years = sorted({b.year for b in cat.books if b.year}, reverse=True)
        self.render("catalogue.html", routes.catalogue(),
                    seo.PageMeta(f"Catalogue — {cfg.site_title}", f"Tous les livres de {cfg.site_title}.",
                                 routes.catalogue(), json_ld=[seo.collection_page_ld(cfg, "Catalogue", routes.catalogue(), cat.books)]),
                    active="catalogue", disciplines=disciplines, years=years)

        if cat.actus:
            self.render("actualites.html", routes.actualites(),
                        seo.PageMeta(f"Actualités — {cfg.site_title}", f"Les actualités de {cfg.site_title}.",
                                     routes.actualites()), active="actualites")

        for p in cat.pages:
            path = routes.page(p.slug)
            self.render("page.html", path, seo.PageMeta(f"{p.title} — {cfg.site_title}", p.content_md, path),
                        active=f"page:{p.slug}", page=p)

        self.render("404.html", routes.not_found(),
                    seo.PageMeta(f"Page introuvable — {cfg.site_title}", noindex=True),
                    absolute_links=bool(cfg.site_url), sitemap=False)
