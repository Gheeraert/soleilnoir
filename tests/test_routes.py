from soleil import routes


def test_relative_links_between_pages():
    assert routes.href("index.html", "livres/a.html") == "livres/a.html"
    assert routes.href("livres/a.html", "index.html") == "../index.html"
    assert routes.href("livres/a.html", "auteurs/b.html") == "../auteurs/b.html"
    assert routes.href("etudes/index.html", "assets/css/site.css") == "../assets/css/site.css"
