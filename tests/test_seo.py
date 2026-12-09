from soleil.config import SiteConfig
from soleil.seo import absolute_url, json_ld_script, sitemap_xml


def test_absolute_url_keeps_subpath():
    base = "https://melancholia.fr/soleilnoir"
    assert absolute_url(base) == "https://melancholia.fr/soleilnoir/"
    assert absolute_url(base, "livres/x.html") == "https://melancholia.fr/soleilnoir/livres/x.html"
    assert absolute_url(base, "etudes/index.html") == "https://melancholia.fr/soleilnoir/etudes/"
    assert absolute_url("", "x.html") == ""


def test_json_ld_cannot_close_script():
    out = json_ld_script({"name": "</script><script>alert(1)</script>"})
    assert "</script><script>" not in out


def test_config_base_path():
    assert SiteConfig(site_url="https://melancholia.fr/soleilnoir").base_path == "/soleilnoir"
    assert SiteConfig(site_url="https://exemple.fr").base_path == ""


def test_sitemap_requires_site_url():
    assert "<loc>" not in sitemap_xml(SiteConfig(), [("index.html", None)])
