import json

import pytest
from openpyxl import load_workbook

from soleil.build import BuildBlocked, build_site


def test_full_build(classeur_essai, tmp_path):
    out = tmp_path / "site"
    res = build_site(classeur_essai, out)
    assert not res.report.blocking
    for rel in ["index.html", "catalogue.html", "etudes/index.html", "fictions/index.html",
                "livres/arria-marcella.html", "auteurs/tony-gheeraert.html", "manuscrits.html",
                "mentions-legales.html", "404.html", "sitemap.xml", ".htaccess", "catalogue.json",
                "assets/css/site.css", "assets/js/catalogue.js"]:
        assert (out / rel).is_file(), rel
    page = (out / "livres/arria-marcella.html").read_text(encoding="utf-8")
    assert 'href="../assets/css/site.css"' in page
    assert '"@type":"Book"' in page
    assert 'noindex' in page  # le classeur d'essai est en mode draft
    notfound = (out / "404.html").read_text(encoding="utf-8")
    assert 'href="/soleilnoir/catalogue.html"' in notfound
    assert "ErrorDocument 404 /soleilnoir/404.html" in (out / ".htaccess").read_text()


def test_pages_placeholders_are_filled(classeur_essai, tmp_path):
    wb = load_workbook(classeur_essai)
    for row in wb["CONFIG"].iter_rows(min_row=2):
        if row[0].value == "manuscrits_email":
            row[1].value = "manuscrits@exemple.fr"
    wb.save(classeur_essai)
    out = tmp_path / "site"
    build_site(classeur_essai, out)
    html = (out / "manuscrits.html").read_text(encoding="utf-8")
    assert "manuscrits@exemple.fr" in html and "{manuscrits_email}" not in html


def test_slug_change_blocks_second_build(classeur_essai, tmp_path):
    out = tmp_path / "site"
    build_site(classeur_essai, out)
    wb = load_workbook(classeur_essai)
    ws = wb["LIVRES"]
    ws["B2"] = "nouveau-slug"
    wb.save(classeur_essai)
    with pytest.raises(BuildBlocked) as exc:
        build_site(classeur_essai, out)
    assert any(i.code == "BOOK_SLUG_CHANGED" for i in exc.value.report.blocking)
    # le site précédent est intact
    assert (out / "livres/arria-marcella.html").is_file()
    build_site(classeur_essai, out, force=True)
    assert (out / "livres/nouveau-slug.html").is_file()
    assert not (out / "livres/arria-marcella.html").exists()
    ids = {b["id13"] for b in json.loads((out / "catalogue.json").read_text(encoding="utf-8"))["livres"]}
    assert "9791099999009" in ids
