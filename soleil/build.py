"""Orchestration : classeur -> contrôles -> site statique."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Optional

from . import routes, seo
from .model import Catalogue, build_catalogue
from .output_transaction import staged_output
from .render import Renderer
from .validation import Report
from .workbook import read_workbook


class BuildBlocked(RuntimeError):
    def __init__(self, report: Report):
        super().__init__(report.summary())
        self.report = report


@dataclass
class BuildResult:
    catalogue: Catalogue
    report: Report
    out_dir: Path


def check_published_slugs(cat: Catalogue, out_dir: Path, report: Report) -> None:
    """Un ISBN déjà publié ne doit pas changer d'URL sans qu'on le sache."""
    previous = out_dir / "catalogue.json"
    if not previous.exists():
        return
    try:
        old = {r["id13"]: r["slug"] for r in json.loads(previous.read_text(encoding="utf-8"))["livres"]}
    except Exception:
        report.warn("PREVIOUS_CATALOGUE_UNREADABLE", "", None, f"{previous} illisible : contrôle des URL ignoré.")
        return
    for b in cat.books:
        if b.id13 in old and old[b.id13] != b.slug:
            report.block("BOOK_SLUG_CHANGED", "LIVRES", b.row,
                         f"L'URL de « {b.titre} » changerait ({old[b.id13]} -> {b.slug}). "
                         f"Recopiez « {old[b.id13]} » dans la colonne slug, ou utilisez --force.")


def catalogue_json(cat: Catalogue) -> dict:
    return {
        "site": cat.config.site_title,
        "livres": [
            {
                "id13": b.id13, "slug": b.slug, "titre": b.titre, "sous_titre": b.sous_titre,
                "auteurs": [c.author.display_name for c in b.authors], "domaine": b.domain_id,
                "collection": b.collection_id, "disciplines": b.disciplines,
                "date_parution": b.date_parution.isoformat() if b.date_parution else "",
                "url": routes.book(b.slug),
                "offres": [{"canal": o.channel, "format": o.format_key, "url": o.url, "prix": o.price,
                            "devise": o.currency} for o in b.offers],
            }
            for b in cat.books
        ],
    }


def _copy_tree(src: Path, dst: Path) -> None:
    for item in src.rglob("*"):
        if item.is_file() and not item.name.startswith("."):
            target = dst / item.relative_to(src)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)


def _copy_static(dst: Path) -> None:
    root = resources.files("soleil") / "static"
    with resources.as_file(root) as static_dir:
        _copy_tree(Path(static_dir), dst / "assets")


def _copy_covers(cat: Catalogue, covers_dir: Optional[Path], dst: Path, report: Report) -> None:
    wanted = {b.cover_file: b for b in cat.books if b.cover_file}
    if not wanted:
        return
    (dst / "covers").mkdir(parents=True, exist_ok=True)
    for name, book in wanted.items():
        src = covers_dir / name if covers_dir else None
        if src and src.is_file():
            shutil.copy2(src, dst / "covers" / name)
        else:
            report.warn("COVER_FILE_NOT_FOUND", "LIVRES", book.row,
                        f"Fichier de couverture introuvable pour « {book.titre} » : {name}.")
            book.cover_file = ""


def _write_server_files(cat: Catalogue, dst: Path, entries) -> None:
    cfg = cat.config
    (dst / "catalogue.json").write_text(json.dumps(catalogue_json(cat), ensure_ascii=False, indent=1),
                                        encoding="utf-8")
    if cfg.site_url:
        (dst / "sitemap.xml").write_text(seo.sitemap_xml(cfg, entries), encoding="utf-8")
        (dst / "robots-racine.txt").write_text(
            "# À ajouter au robots.txt situé à la racine du domaine (il n'est pas lu dans un sous-dossier).\n"
            + seo.robots_snippet(cfg), encoding="utf-8")
    error_doc = f"{cfg.base_path}/404.html" if cfg.site_url else "/404.html"
    htaccess = [
        "# Généré par le générateur Soleil noir (hébergement Apache / OVH mutualisé).",
        f"ErrorDocument 404 {error_doc}",
        "Options -Indexes",
        "AddDefaultCharset UTF-8",
        "<IfModule mod_expires.c>",
        "  ExpiresActive On",
        '  ExpiresByType text/css "access plus 1 week"',
        '  ExpiresByType image/jpeg "access plus 1 month"',
        '  ExpiresByType image/png "access plus 1 month"',
        '  ExpiresByType image/webp "access plus 1 month"',
        "</IfModule>",
    ]
    if cfg.is_draft:
        htaccess += ["<IfModule mod_headers.c>", '  Header set X-Robots-Tag "noindex, nofollow"', "</IfModule>"]
    (dst / ".htaccess").write_text("\n".join(htaccess) + "\n", encoding="utf-8")
    token = cfg.google_site_verification
    if token.startswith("google") and token.endswith(".html"):
        (dst / token).write_text(f"google-site-verification: {token}", encoding="utf-8")


def build_site(excel: Path, out_dir: Path, covers_dir: Optional[Path] = None,
               assets_dir: Optional[Path] = None, force: bool = False,
               validate_only: bool = False) -> BuildResult:
    excel, out_dir = Path(excel), Path(out_dir)
    wb = read_workbook(excel)
    cat, report = build_catalogue(wb)
    check_published_slugs(cat, out_dir, report)

    if validate_only or (report.blocking and not force):
        report.write_csv(excel.parent / "validation.csv")
        if report.blocking and not validate_only:
            raise BuildBlocked(report)
        return BuildResult(cat, report, out_dir)

    with staged_output(out_dir) as tx:
        staging = tx.staging_dir
        for child in staging.iterdir():  # on repart de zéro : pas de pages orphelines
            shutil.rmtree(child) if child.is_dir() else child.unlink()
        _copy_static(staging)
        if assets_dir and Path(assets_dir).is_dir():
            _copy_tree(Path(assets_dir), staging / "assets")
        _copy_covers(cat, Path(covers_dir) if covers_dir else None, staging, report)
        renderer = Renderer(cat, staging)
        renderer.build_all()
        _write_server_files(cat, staging, renderer.written)
        report.write_csv(staging / "validation.csv")
        tx.commit()
    return BuildResult(cat, report, out_dir)


def main(argv: Optional[list[str]] = None) -> int:
    p = argparse.ArgumentParser(prog="soleil", description="Génère le site des Éditions Soleil noir.")
    p.add_argument("--excel", required=True, type=Path, help="Classeur .xlsx")
    p.add_argument("--out", required=True, type=Path, help="Dossier de sortie")
    p.add_argument("--covers-dir", type=Path, help="Dossier des couvertures")
    p.add_argument("--assets-dir", type=Path, help="Dossier d'images et fichiers à publier dans assets/")
    p.add_argument("--force", action="store_true", help="Générer malgré les erreurs bloquantes")
    p.add_argument("--validate-only", action="store_true", help="Contrôler le classeur sans générer")
    args = p.parse_args(argv)
    try:
        res = build_site(args.excel, args.out, args.covers_dir, args.assets_dir, args.force, args.validate_only)
    except BuildBlocked as exc:
        for i in exc.report.blocking:
            print(f"[BLOQUANT] {i.sheet} l.{i.row or '-'} {i.code} : {i.message}", file=sys.stderr)
        print(f"Génération interrompue : {exc.report.summary()}.", file=sys.stderr)
        return 2
    for i in res.report.warnings:
        print(f"[alerte] {i.sheet} l.{i.row or '-'} {i.code} : {i.message}")
    action = "Contrôle terminé" if args.validate_only else f"Site généré dans {res.out_dir}"
    print(f"{action} ({len(res.catalogue.books)} livre(s), {res.report.summary()}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
