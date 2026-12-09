from soleil.isbn import (asin_from_url, clean_isbn, is_valid_isbn13, isbn13_to_isbn10, offer_url)


def test_isbn13_checksum():
    assert is_valid_isbn13("9782070360024")
    assert not is_valid_isbn13("9782070360025")
    assert not is_valid_isbn13("1234567890123")


def test_clean_isbn_from_excel_float_and_hyphens():
    assert clean_isbn(9782070360024.0) == "9782070360024"
    assert clean_isbn("978-2-07-036002-4") == "9782070360024"


def test_isbn10_only_for_978():
    assert isbn13_to_isbn10("9782070360024") == "2070360024"
    assert isbn13_to_isbn10("9791099999009") is None


def test_asin_from_search_url():
    url = ("https://www.amazon.fr/Arria-Marcella-Souvenir/dp/B0D5RPP8RZ/ref=sr_1_6?"
           "crid=XYZ&keywords=tony&qid=1&sr=8-6")
    assert asin_from_url(url) == "B0D5RPP8RZ"


def test_amazon_offer_url_is_canonical_with_tag():
    url = "https://www.amazon.fr/Arria/dp/B0D5RPP8RZ/ref=sr_1_6?keywords=x"
    assert offer_url("amazon_fr", url, amazon_tag="soleilnoir-21") == \
        "https://www.amazon.fr/dp/B0D5RPP8RZ?tag=soleilnoir-21"


def test_amazon_offer_url_from_asin_only():
    assert offer_url("amazon_com", asin="B0C1J9FB93") == "https://www.amazon.com/dp/B0C1J9FB93"


def test_non_amazon_url_untouched():
    assert offer_url("bod", "https://www.bod.fr/livre/x", amazon_tag="t-21") == "https://www.bod.fr/livre/x"
