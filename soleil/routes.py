"""Chemins publics : un seul endroit connaît la forme des URL."""

from __future__ import annotations

from posixpath import dirname, relpath


def home() -> str: return "index.html"
def catalogue() -> str: return "catalogue.html"
def actualites() -> str: return "actualites.html"
def authors_index() -> str: return "auteurs/index.html"
def not_found() -> str: return "404.html"
def book(slug: str) -> str: return f"livres/{slug}.html"
def author(slug: str) -> str: return f"auteurs/{slug}.html"
def domain(slug: str) -> str: return f"{slug}/index.html"
def collection(slug: str) -> str: return f"collections/{slug}.html"
def page(slug: str) -> str: return f"{slug}.html"
def cover(filename: str) -> str: return f"covers/{filename}"


def root_prefix(public_path: str) -> str:
    """Préfixe relatif vers la racine du site depuis une page : « . » ou « .. »."""
    depth = public_path.count("/")
    return "." if depth == 0 else "/".join([".."] * depth)


def href(from_path: str, to_path: str) -> str:
    """Lien relatif entre deux pages publiques."""
    base = dirname(from_path) or "."
    rel = relpath(to_path, base)
    return rel
