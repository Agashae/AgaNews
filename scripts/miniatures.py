"""
Génère des miniatures légères (WebP) pour les images d'aperçu de la page d'accueil.

Pourquoi : les cartes affichent les images en ~550x340 px, mais les photos d'origine
font jusqu'à 4032 px et plusieurs centaines de Ko. Le navigateur téléchargeait tout ça
juste pour une petite vignette.

Ce que fait le script :
  1. lit index.html et trouve chaque <img class="preview" src="...">
  2. crée une version réduite dans thumbs/ (même chemin, extension .webp)
  3. remplace le src dans index.html par la miniature

Les photos d'origine ne sont pas modifiées (elles restent utilisées dans les articles).

Utilisation (à relancer après avoir ajouté une nouvelle carte) :
    pip install pillow
    python3 scripts/miniatures.py
"""

import re
from pathlib import Path

from PIL import Image, ImageOps

RACINE = Path(__file__).resolve().parent.parent
INDEX = RACINE / "index.html"
DOSSIER_MINIATURES = "thumbs"
LARGEUR_MAX = 1100  # carte ~550 px de large x2 pour les écrans haute densité
HAUTEUR_MAX = 680   # hauteur de .preview (340 px) x2
QUALITE = 80

html = INDEX.read_text(encoding="utf-8")


def miniature(match):
    src = match.group(2)

    # déjà une miniature : rien à faire
    if src.startswith(DOSSIER_MINIATURES + "/"):
        return match.group(0)

    original = RACINE / src
    if not original.exists():
        print(f"introuvable : {src}")
        return match.group(0)

    cible_rel = Path(DOSSIER_MINIATURES) / Path(src).with_suffix(".webp")
    cible = RACINE / cible_rel
    cible.parent.mkdir(parents=True, exist_ok=True)

    if not cible.exists():
        with Image.open(original) as img:
            img = ImageOps.exif_transpose(img)  # garde la bonne orientation des photos de téléphone
            # object-fit: cover remplit toute la carte, donc l'image doit couvrir
            # LARGEUR_MAX x HAUTEUR_MAX (on ne l'agrandit jamais)
            ratio = max(LARGEUR_MAX / img.width, HAUTEUR_MAX / img.height)
            if ratio < 1:
                img = img.resize((round(img.width * ratio), round(img.height * ratio)), Image.LANCZOS)
            img.save(cible, "WEBP", quality=QUALITE, method=6)
        avant = original.stat().st_size / 1024
        apres = cible.stat().st_size / 1024
        print(f"{src} : {avant:.0f} Ko -> {apres:.0f} Ko")

    return f'{match.group(1)}{cible_rel.as_posix()}{match.group(3)}'


nouveau = re.sub(r'(<img class="preview"[^>]*?src=")([^"]+)(")', miniature, html)

if nouveau != html:
    INDEX.write_text(nouveau, encoding="utf-8")
    print("index.html mis à jour")
else:
    print("rien à changer")
