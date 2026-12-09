from openpyxl import load_workbook

from soleil.model import build_catalogue
from soleil.workbook import read_workbook


def _edit(path, sheet, row, col_name, value):
    wb = load_workbook(path)
    ws = wb[sheet]
    cols = [c.value for c in ws[1]]
    ws.cell(row=row, column=cols.index(col_name) + 1, value=value)
    wb.save(path)


def test_essai_loads_without_blocking(classeur_essai):
    cat, report = build_catalogue(read_workbook(classeur_essai))
    assert not report.blocking, report.blocking
    assert [d.id for d in cat.domains] == ["fictions", "etudes"]
    assert len(cat.books) == 2
    arria = cat.book_by_id("9791099999009")
    assert arria.credit_line == "Théophile Gautier"
    assert [c.role for c in arria.secondary_contributions] == ["editeur"]
    assert arria.offers[0].url == "https://www.amazon.fr/dp/B0D5RPP8RZ"
    assert arria.display_cover_alt == "Couverture d’Arria Marcella"


def test_invalid_isbn_blocks(classeur_essai):
    _edit(classeur_essai, "LIVRES", 2, "id13", "9791099999008")
    _, report = build_catalogue(read_workbook(classeur_essai))
    assert any(i.code == "BOOK_ISBN_INVALID" for i in report.blocking)


def test_unknown_domain_blocks(classeur_essai):
    _edit(classeur_essai, "LIVRES", 2, "domaine_id", "poesie")
    _, report = build_catalogue(read_workbook(classeur_essai))
    assert any(i.code == "BOOK_DOMAIN_UNKNOWN" for i in report.blocking)


def test_inactive_book_is_hidden(classeur_essai):
    _edit(classeur_essai, "LIVRES", 2, "active_site", 0)
    cat, _ = build_catalogue(read_workbook(classeur_essai))
    assert cat.book_by_id("9791099999009") is None


def test_affiliate_tag_applied_to_amazon_offers(classeur_essai):
    wb = load_workbook(classeur_essai)
    ws = wb["CONFIG"]
    for row in ws.iter_rows(min_row=2):
        if row[0].value == "amazon_tag":
            row[1].value = "soleilnoir-21"
    wb.save(classeur_essai)
    cat, _ = build_catalogue(read_workbook(classeur_essai))
    assert cat.books[0].offers[0].url.endswith("?tag=soleilnoir-21")


def test_bod_offer_is_just_another_row(classeur_essai):
    wb = load_workbook(classeur_essai)
    wb["OFFRES"].append(["9791099999009", "bod", "broche", "", "", "https://www.bod.fr/x", 12.5, "EUR", "", 1])
    wb.save(classeur_essai)
    cat, report = build_catalogue(read_workbook(classeur_essai))
    arria = cat.book_by_id("9791099999009")
    assert [o.channel for o in arria.offers] == ["amazon_fr", "bod"]
    assert not report.blocking
