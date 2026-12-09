"""Configuration du site, lue dans l'onglet CONFIG (colonnes key / value)."""

from __future__ import annotations

import dataclasses
from typing import Any, Dict
from urllib.parse import urlsplit

from .utils import as_str, norm_bool, to_int


@dataclasses.dataclass
class SiteConfig:
    site_title: str = "Éditions Soleil noir"
    baseline: str = ""
    site_url: str = ""                 # ex. https://melancholia.fr/soleilnoir
    site_description: str = ""
    lang: str = "fr"
    site_status: str = "live"          # live | draft (draft = noindex partout)

    contact_email: str = ""
    manuscrits_email: str = ""

    # Vente
    amazon_tag: str = ""               # identifiant Partenaires Amazon (ex. soleilnoir-21)
    canaux_ordre: str = "amazon_fr,amazon_com,bod,librairie"
    show_price: bool = True

    # Référencement
    google_site_verification: str = ""
    social_image: str = ""             # chemin publié (assets/...) ou URL absolue

    # Identité légale (personne physique)
    editeur_nom: str = ""              # directeur ou directrice de la publication
    editeur_ville: str = ""
    hebergeur: str = "OVH SAS, 2 rue Kellermann, 59100 Roubaix, France"

    # Accueil
    home_featured_count: int = 6
    footer_text: str = ""

    # Publication FTP (optionnelle ; à ne jamais committer)
    ftp_host: str = ""
    ftp_user: str = ""
    ftp_password: str = ""
    ftp_remote_dir: str = ""
    ftp_tls: bool = True

    @property
    def is_draft(self) -> bool:
        return self.site_status.strip().lower() == "draft"

    @property
    def base_path(self) -> str:
        """Chemin du site sur le serveur, ex. « /soleilnoir » (vide si racine)."""
        path = urlsplit(self.site_url).path.rstrip("/") if self.site_url else ""
        return path

    @property
    def channel_order(self) -> list[str]:
        return [c.strip().lower() for c in self.canaux_ordre.split(",") if c.strip()]


def load_config(rows: list[Dict[str, Any]]) -> SiteConfig:
    cfg = SiteConfig()
    kv: Dict[str, Any] = {}
    for r in rows:
        key = as_str(r.get("key") or r.get("clé") or r.get("cle"))
        if key:
            kv[key] = r.get("value", r.get("valeur"))
    for field in dataclasses.fields(cfg):
        if field.name not in kv or as_str(kv[field.name]) == "":
            continue
        raw = kv[field.name]
        if field.type in (bool, "bool"):
            setattr(cfg, field.name, norm_bool(raw))
        elif field.type in (int, "int"):
            val = to_int(raw)
            if val is not None:
                setattr(cfg, field.name, val)
        else:
            setattr(cfg, field.name, as_str(raw))
    cfg.site_url = cfg.site_url.rstrip("/")
    return cfg
