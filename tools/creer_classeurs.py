"""Crée le classeur modèle vide (gabarit/) et le classeur d'essai (exemples/).

Usage : python tools/creer_classeurs.py
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]

COLUMNS = {
    "CONFIG": ["key", "value", "comment"],
    "PAGES": ["slug", "title", "nav_label", "nav_order", "in_footer", "is_published", "content_md"],
    "DOMAINES": ["domaine_id", "name", "slug", "order", "accroche", "description_md", "image"],
    "COLLECTIONS": ["collection_id", "domaine_id", "name", "slug", "order", "is_active", "description_md"],
    "LIVRES": ["id13", "slug", "titre", "sous_titre", "domaine_id", "collection_id", "numero_collection",
               "date_parution", "statut", "langue", "pages", "format_mm", "disciplines", "mots_cles",
               "accroche", "quatrieme_md", "table_md", "extrait_md", "extrait_pdf", "cover_file", "cover_alt",
               "featured", "ordre_accueil", "active_site"],
    "AUTEURS": ["auteur_id", "nom", "prenom", "slug", "bio_md", "photo", "site_web", "idref", "orcid", "isni",
                "wikidata"],
    "CONTRIBUTIONS": ["id13", "auteur_id", "role", "ordre"],
    "OFFRES": ["id13", "canal", "format", "isbn_format", "asin", "url", "prix", "devise", "disponibilite", "actif"],
    "PRESSE": ["id13", "source", "date", "extrait", "url"],
    "ACTUS": ["titre", "date", "texte_md", "id13", "lien", "image", "is_active"],
}

HELP = {
    ("LIVRES", "id13"): "ISBN-13 de l'édition de référence, sans tirets. Clé stable : ne jamais la changer.",
    ("LIVRES", "slug"): "Fin de l'URL (livres/<slug>.html). Laisser vide pour la calculer depuis le titre ; "
                        "une fois le livre en ligne, ne plus la modifier.",
    ("LIVRES", "statut"): "disponible, a_paraitre ou epuise.",
    ("LIVRES", "disciplines"): "Séparées par des points-virgules : Lettres ; Philosophie ; Histoire ; Théologie.",
    ("LIVRES", "featured"): "1 pour mettre le livre en avant sur l'accueil.",
    ("LIVRES", "active_site"): "0 pour masquer le livre sans l'effacer.",
    ("OFFRES", "canal"): "amazon_fr, amazon_com, amazon_de, bod, librairie…",
    ("OFFRES", "asin"): "Identifiant Amazon (10 caractères), lisible dans l'URL après /dp/.",
    ("OFFRES", "url"): "Facultatif pour Amazon : le lien est reconstruit à partir de l'ASIN, "
                       "avec l'identifiant Partenaires.",
    ("OFFRES", "isbn_format"): "ISBN propre à ce format ou à ce canal (par ex. un ISBN BoD), si différent de id13.",
    ("CONTRIBUTIONS", "role"): "auteur, editeur, directeur, traducteur, prefacier, illustrateur.",
}

LISTS = {
    ("LIVRES", "statut"): "disponible,a_paraitre,epuise",
    ("LIVRES", "domaine_id"): "fictions,etudes",
    ("OFFRES", "canal"): "amazon_fr,amazon_com,amazon_de,amazon_uk,bod,librairie",
    ("OFFRES", "format"): "broche,relie,kindle,ebook",
    ("CONTRIBUTIONS", "role"): "auteur,editeur,directeur,traducteur,prefacier,illustrateur",
}

CONFIG = [
    ("site_title", "Éditions Soleil noir", "Nom affiché partout"),
    ("baseline", "Des livres que l’on ne trouve pas par hasard", "Phrase d'accroche de l'accueil"),
    ("site_url", "https://melancholia.fr/soleilnoir", "URL publique, sans barre finale"),
    ("site_description", "Fictions de recherche-création, études de lettres, de philosophie, d’histoire "
                         "et de théologie : une petite maison pour des livres singuliers.",
     "Description générale (moteurs de recherche, partage)"),
    ("site_status", "draft", "draft = préversion non indexée ; live = en ligne"),
    ("lang", "fr", ""),
    ("contact_email", "", "Adresse de contact affichée"),
    ("manuscrits_email", "", "Adresse dédiée aux manuscrits"),
    ("amazon_tag", "", "Identifiant Partenaires Amazon (ex. soleilnoir-21) ; vide = pas d'affiliation"),
    ("canaux_ordre", "amazon_fr,amazon_com,bod,librairie", "Ordre des boutons d'achat"),
    ("show_price", 1, "1 = afficher les prix"),
    ("google_site_verification", "", "Code de la balise meta, ou nom du fichier googleXXXX.html"),
    ("social_image", "", "Image de partage par défaut, ex. assets/img/partage.jpg"),
    ("editeur_nom", "", "Nom de l'éditeur du site (personne physique)"),
    ("editeur_ville", "", "Commune"),
    ("hebergeur", "OVH SAS, 2 rue Kellermann, 59100 Roubaix, France", "Hébergeur (mentions légales)"),
    ("home_featured_count", 6, "Nombre de livres mis en avant sur l'accueil"),
    ("footer_text", "", ""),
]

DOMAINES = [
    ("fictions", "Fictions", "fictions", 1,
     "La recherche-création en lettres : récits, romans, proses qui pensent.", "", ""),
    ("etudes", "Études", "etudes", 2,
     "Monographies et éditions en lettres, philosophie, histoire et théologie.", "", ""),
]

PAGE_MAISON = """**{site_title}** est une petite maison d’édition indépendante. Elle publie des livres
que les algorithmes des grandes plateformes enfouissent : des fictions issues de la recherche-création,
et des études exigeantes en lettres, philosophie, histoire et théologie.

## Le soleil noir

Le nom vient du vers de Nerval, « le Soleil noir de la Mélancolie », et l’emblème de la gravure
*Melencolia I* d’Albrecht Dürer (1514) : l’ange pensif entouré de ses instruments, entre
l’imagination et le savoir.

## Comment nous travaillons

Nos livres sont imprimés à la demande et vendus en ligne. Chaque titre est relu, mis en page
et présenté avec soin.
"""

PAGE_MANUSCRITS = """Vous avez écrit une fiction de recherche-création, une monographie ou une édition de texte
en lettres, philosophie, histoire ou théologie ? Nous lisons les manuscrits qui nous sont proposés
et rendons à chaque auteur un avis motivé.

## Ce que nous publions

- **Fictions** : récits et romans nourris par la recherche, proses hybrides, textes qui pensent.
- **Études** : monographies, essais savants, éditions critiques et annotées.

## Comment se passe l’expertise

1. Vous envoyez votre proposition à **{manuscrits_email}**, avec pour objet
   « Manuscrit — titre — votre nom ».
2. Nous accusons réception et confions le texte à un ou deux lecteurs.
3. Vous recevez un avis écrit et motivé, que le projet soit retenu ou non.

[À compléter : délai indicatif, conditions de publication en auto-édition, répartition des frais et des droits.]

## Pièces à joindre

- une présentation du projet (une page) ;
- le sommaire ;
- le texte complet ou un extrait significatif (PDF ou Word) ;
- une courte notice biographique.

## Vos données

Les informations et fichiers que vous nous adressez servent uniquement à l’examen de votre proposition.
Ils ne sont transmis qu’aux lecteurs chargés de l’expertise. Ils sont supprimés au plus tard
[durée à préciser] après notre réponse si le projet n’est pas retenu. Vous pouvez demander à tout moment
l’accès à vos données ou leur effacement en écrivant à {manuscrits_email}.
Voir aussi notre [politique de confidentialité](confidentialite.html).
"""

PAGE_MENTIONS = """## Éditeur du site

{editeur_nom}, {editeur_ville}.
Contact : {contact_email}

Directeur de la publication : {editeur_nom}.

## Hébergement

{hebergeur}.

## Propriété intellectuelle

Les textes, couvertures et visuels de ce site sont protégés. Toute reproduction demande une autorisation
préalable, sauf exceptions prévues par la loi.

L’image de *Melencolia I* d’Albrecht Dürer (1514) appartient au domaine public.

## Liens d’achat

Les livres sont vendus par des boutiques tierces. Les liens vers Amazon peuvent être des liens
d’affiliation : la maison perçoit alors une petite commission, sans surcoût pour vous.
"""

PAGE_CONFIDENTIALITE = """Ce site ne dépose aucun cookie et n’utilise aucun outil de mesure d’audience.

## Données que nous recevons

Nous ne recevons de données personnelles que si vous nous écrivez : message de contact ou proposition
de manuscrit. Elles servent uniquement à vous répondre et, pour les manuscrits, à leur expertise.

- Responsable du traitement : {editeur_nom}.
- Base légale : votre demande (mesures précontractuelles pour les manuscrits).
- Destinataires : l’éditeur et, pour les manuscrits, les lecteurs chargés de l’expertise.
- Durée de conservation : [à préciser].

## Vos droits

Vous pouvez demander l’accès à vos données, leur rectification ou leur effacement en écrivant à
{contact_email}. Vous pouvez aussi saisir la CNIL (www.cnil.fr).

## Liens sortants

En suivant un lien d’achat, vous quittez ce site : la politique de confidentialité de la boutique
s’applique alors.
"""

PAGES = [
    ("la-maison", "La maison", "La maison", 20, 1, 1, PAGE_MAISON),
    ("manuscrits", "Proposer un manuscrit", "Proposer un manuscrit", 10, 1, 1, PAGE_MANUSCRITS),
    ("mentions-legales", "Mentions légales", "", 90, 1, 1, PAGE_MENTIONS),
    ("confidentialite", "Politique de confidentialité", "", 91, 1, 1, PAGE_CONFIDENTIALITE),
]

# Jeu d'essai : les deux titres pilotes. Les ISBN ci-dessous sont des ISBN FICTIFS mais valides
# (préfixe 979-10-99999), à remplacer par les vrais.
ESSAI_LIVRES = [
    dict(id13="9791099999009", slug="arria-marcella", titre="Arria Marcella", sous_titre="Souvenir de Pompéi",
         domaine_id="etudes", statut="disponible", langue="fr", disciplines="Lettres",
         mots_cles="Gautier ; Pompéi ; récit fantastique ; XIXe siècle",
         accroche="[À compléter]", quatrieme_md="[Quatrième de couverture à compléter]",
         featured=1, ordre_accueil=1, active_site=1),
    dict(id13="9791099999016", slug="petit-guide-methodologique-recherche-lettres",
         titre="Petit guide méthodologique de la recherche en Lettres", domaine_id="etudes",
         statut="disponible", langue="fr", disciplines="Lettres", mots_cles="méthodologie ; mémoire ; recherche",
         accroche="[À compléter]", quatrieme_md="[Quatrième de couverture à compléter]",
         featured=1, ordre_accueil=2, active_site=1),
]
ESSAI_AUTEURS = [
    dict(auteur_id="gautier-theophile", nom="Gautier", prenom="Théophile",
         bio_md="Théophile Gautier (1811-1872), poète, romancier et critique."),
    dict(auteur_id="gheeraert-tony", nom="Gheeraert", prenom="Tony", bio_md="[Notice biographique à compléter]"),
]
ESSAI_CONTRIB = [
    dict(id13="9791099999009", auteur_id="gautier-theophile", role="auteur", ordre=1),
    dict(id13="9791099999009", auteur_id="gheeraert-tony", role="editeur", ordre=2),
    dict(id13="9791099999016", auteur_id="gheeraert-tony", role="auteur", ordre=1),
]
ESSAI_OFFRES = [
    dict(id13="9791099999009", canal="amazon_fr", format="broche", asin="B0D5RPP8RZ", devise="EUR", actif=1),
    dict(id13="9791099999016", canal="amazon_fr", format="broche", asin="B0C1J9FB93", devise="EUR", actif=1),
]


def _sheet(wb: Workbook, name: str, rows: list) -> None:
    ws = wb.create_sheet(name)
    cols = COLUMNS[name]
    ws.append(cols)
    for c, col in enumerate(cols, start=1):
        cell = ws.cell(row=1, column=c)
        cell.font = Font(bold=True, color="F4EFE4")
        cell.fill = PatternFill("solid", fgColor="1B1A17")
        if (name, col) in HELP:
            cell.comment = Comment(HELP[(name, col)], "Soleil noir")
        width = 60 if col.endswith("_md") or col in {"comment", "value"} else max(12, len(col) + 4)
        ws.column_dimensions[cell.column_letter].width = width
        if (name, col) in LISTS:
            dv = DataValidation(type="list", formula1=f'"{LISTS[(name, col)]}"', allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(f"{cell.column_letter}2:{cell.column_letter}1000")
    for r in rows:
        ws.append([r.get(c) for c in cols] if isinstance(r, dict) else list(r))
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=isinstance(cell.value, str) and len(cell.value) > 60)
    ws.freeze_panes = "A2"


def make(path: Path, essai: bool) -> None:
    wb = Workbook()
    readme = wb.active
    readme.title = "LISEZ-MOI"
    lines = [
        "Classeur du site des Éditions Soleil noir",
        "",
        "Une ligne = un objet. Ne renommez pas les onglets ni les en-têtes de colonnes.",
        "LIVRES : un livre (clé id13 = ISBN-13). AUTEURS : une personne. CONTRIBUTIONS : qui a fait quoi sur quel livre.",
        "OFFRES : un livre dans une boutique et un format (Amazon aujourd'hui, BoD demain : il suffira d'ajouter des lignes).",
        "Les textes longs (colonnes *_md) s'écrivent en Markdown : **gras**, *italique*, listes avec des tirets.",
        "Dans PAGES, {manuscrits_email}, {contact_email}, {editeur_nom}… sont remplacés par les valeurs de CONFIG.",
        "Survolez les en-têtes de colonnes pour lire l'aide.",
    ]
    if essai:
        lines.append("ATTENTION : jeu d'essai. Les ISBN 979-10-99999-… sont fictifs et doivent être remplacés.")
    for line in lines:
        readme.append([line])
    readme.column_dimensions["A"].width = 120
    readme["A1"].font = Font(bold=True, size=14)

    _sheet(wb, "CONFIG", CONFIG)
    _sheet(wb, "PAGES", PAGES)
    _sheet(wb, "DOMAINES", DOMAINES)
    _sheet(wb, "COLLECTIONS", [])
    _sheet(wb, "LIVRES", ESSAI_LIVRES if essai else [])
    _sheet(wb, "AUTEURS", ESSAI_AUTEURS if essai else [])
    _sheet(wb, "CONTRIBUTIONS", ESSAI_CONTRIB if essai else [])
    _sheet(wb, "OFFRES", ESSAI_OFFRES if essai else [])
    _sheet(wb, "PRESSE", [])
    _sheet(wb, "ACTUS", [dict(titre="Ouverture du site", date=date(2026, 12, 9),
                              texte_md="Les Éditions Soleil noir ouvrent leur vitrine.", is_active=1)] if essai else [])
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


if __name__ == "__main__":
    make(ROOT / "gabarit" / "soleilnoir_modele.xlsx", essai=False)
    make(ROOT / "exemples" / "classeur_essai.xlsx", essai=True)
    print("Classeurs créés.", file=sys.stderr)
