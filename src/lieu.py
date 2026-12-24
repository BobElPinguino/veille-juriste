"""Filtre géographique : Île-de-France et alentours proches de cinq villes.

Les communes viennent de data/zone.json, généré par outils/generer_zone.py.
"""

import json
import re
from pathlib import Path

from src.texte import normaliser

ZONE = json.loads((Path(__file__).resolve().parent.parent / "data" / "zone.json").read_text("utf-8"))
CODES_POSTAUX = set(ZONE["codes_postaux"])
ILE_DE_FRANCE = {"75", "77", "78", "91", "92", "93", "94", "95"}
# Départements des villes choisies : quand l'annonce ne donne que ce nom, la
# ville exacte est inconnue et l'offre passe, plutôt que d'en perdre une bonne.
DEPARTEMENTS_VILLES = {"gironde", "rhone", "haute garonne", "seine maritime", "nord"}

BOITE_POSTALE = re.compile(r"\b(?:BP|CS|TSA)\s*\d+(?:\s\d{3})?\b", re.I)
CODE_POSTAL = re.compile(r"\b\d{5}\b")
DEPARTEMENT = re.compile(r"\((\d{2,3})\)")
# Noms courants absents de la liste officielle des communes.
LIEUX_USUELS = re.compile(r"\b(?:ile de france|la defense|saint ouen)\b")


def _developper(texte: str) -> str:
    """« St-Ouen » et « Saint-Ouen » désignent la même commune."""
    return re.sub(r"\bste\b", "sainte", re.sub(r"\bst\b", "saint", normaliser(texte)))


NOMS = {
    departement: re.compile(r"\b(?:" + "|".join(re.escape(_developper(n)) for n in noms) + r")\b")
    for departement, noms in ZONE["communes"].items()
}


def lieu_accepte(ville: str) -> bool:
    if ville == "Non précisée":
        return True  # l'alerte affiche « Non précisée » : à vérifier par la lectrice
    ville = BOITE_POSTALE.sub(" ", ville)
    codes = set(CODE_POSTAL.findall(ville))
    departements = {code[:2] for code in codes} | set(DEPARTEMENT.findall(ville))
    if codes & CODES_POSTAUX or departements & ILE_DE_FRANCE:
        return True

    texte = _developper(ville)
    if LIEUX_USUELS.search(texte):
        return True
    if re.sub(r"\b(?:france|\d+)\b", "", texte).strip() in DEPARTEMENTS_VILLES:
        return True
    # Le département, s'il est connu, écarte les communes homonymes.
    return any(NOMS[d].search(texte) for d in (departements or NOMS) if d in NOMS)
