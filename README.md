# Soleil noir

Générateur de site statique des **Éditions Soleil noir** (`melancholia.fr/soleilnoir`).

Un classeur Excel décrit les livres, les auteurs et les boutiques ; le générateur contrôle le
classeur puis produit un site HTML complet, sans base de données ni code serveur. Il reprend les
principes de [CIDRE](https://github.com/Gheeraert/Cidre) (tableur comme source unique, validation
bloquante, génération transactionnelle) avec une présentation de maison d'édition commerciale.

## Démarrage

```bash
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
python -m pip install -r requirements-dev.txt

python build_site.py --excel exemples/classeur_essai.xlsx --out site --covers-dir exemples/covers
python -m http.server 8000 --directory site   # puis http://localhost:8000
```

Options : `--assets-dir` (images, PDF d'extraits, copiés dans `assets/`), `--validate-only`
(contrôle sans génération), `--force` (générer malgré les erreurs bloquantes).

## Le classeur

Copier `gabarit/soleilnoir_modele.xlsx`, puis remplir les onglets. Une ligne = un objet.

| Onglet | Une ligne = |
| --- | --- |
| CONFIG | un réglage (`key` / `value`) |
| PAGES | une page fixe en Markdown (la maison, manuscrits, mentions légales…) |
| DOMAINES | un domaine : `fictions`, `etudes` |
| COLLECTIONS | une collection, rattachée à un domaine |
| LIVRES | un livre ; clé `id13` = ISBN-13, à ne jamais changer |
| AUTEURS | une personne |
| CONTRIBUTIONS | un lien livre ↔ personne, avec un rôle (auteur, editeur, traducteur…) |
| OFFRES | un livre dans une boutique et un format (Amazon, plus tard BoD) |
| PRESSE | une citation ou une recension |
| ACTUS | une actualité |

**Liens Amazon.** Il suffit de l'ASIN (ou de coller l'URL, même avec ses paramètres de recherche) :
le générateur reconstruit un lien propre `https://www.amazon.fr/dp/ASIN` et y ajoute l'identifiant
Partenaires (`amazon_tag` dans CONFIG). La mention obligatoire apparaît alors en pied de page.

**BoD.** Ajouter des lignes `canal = bod` dans OFFRES, avec `isbn_format` si BoD attribue un autre ISBN.

## Contrôles

Erreurs bloquantes : ISBN invalide ou en double, domaine inconnu, slug en double, auteur inconnu,
changement d'URL d'un livre déjà publié (`BOOK_SLUG_CHANGED`). Les alertes (couverture manquante,
livre disponible sans offre…) n'empêchent pas la génération. Le rapport est écrit dans `validation.csv`.

## Mise en ligne (OVH mutualisé)

- Copier le contenu du dossier de sortie dans `/soleilnoir/` sur l'hébergement.
- `.htaccess` (généré) déclare la page 404 avec le bon chemin.
- `robots.txt` n'est lu qu'à la racine du domaine : ajouter la ligne de `robots-racine.txt`
  au `robots.txt` de melancholia.fr.
- `site_status = draft` produit une préversion en `noindex` ; passer à `live` pour l'ouverture.
- Google Search Console : renseigner `google_site_verification` avec le code de la balise meta,
  ou avec le nom du fichier `googleXXXX.html` (il est alors créé dans le site).

## Développement

```bash
python -m pytest -q
python tools/creer_classeurs.py   # régénère le gabarit et le classeur d'essai
```

Code : `soleil/` (lecture `workbook.py`, modèle et contrôles `model.py`, chemins `routes.py`,
référencement `seo.py`, rendu `render.py` + `templates/`, orchestration `build.py`).
