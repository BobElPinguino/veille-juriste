"""Génère data/zone.json : communes acceptées, d'après l'API officielle geo.api.gouv.fr.

À relancer après un changement de ville ou de rayon : python -m outils.generer_zone
"""

import json
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

import requests

from src.texte import normaliser

RAYON_KM = 10
VILLES = {"Bordeaux": "33063", "Lyon": "69123", "Toulouse": "31555", "Le Havre": "76351", "Lille": "59350"}
# Un peu au-delà du rayon, mais bien reliées à Bordeaux et à Lille.
VILLES_EN_PLUS = {"Pessac": "33318", "Roubaix": "59512", "Tourcoing": "59599"}
ILE_DE_FRANCE = {"75", "77", "78", "91", "92", "93", "94", "95"}
URL = "https://geo.api.gouv.fr/communes?fields=nom,code,codesPostaux,centre,codeDepartement"
FICHIER = Path(__file__).resolve().parent.parent / "data" / "zone.json"


def distance_km(a: dict, b: dict) -> float:
    (lon1, lat1), (lon2, lat2) = (map(radians, c["centre"]["coordinates"]) for c in (a, b))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * asin(sqrt(h))


def main() -> None:
    reponse = requests.get(URL, timeout=60)
    reponse.raise_for_status()
    communes = [c for c in reponse.json() if c.get("centre")]
    centres = [c for c in communes if c["code"] in VILLES.values()]
    assert len(centres) == len(VILLES)

    noms, codes_postaux = {}, set()
    for commune in communes:
        departement = commune["codeDepartement"]
        proche = any(distance_km(commune, c) <= RAYON_KM for c in centres)
        if departement in ILE_DE_FRANCE or proche or commune["code"] in VILLES_EN_PLUS.values():
            noms.setdefault(departement, []).append(normaliser(commune["nom"]))
            if departement not in ILE_DE_FRANCE:
                codes_postaux.update(commune["codesPostaux"])
    zone = {
        "communes": {d: sorted(noms[d]) for d in sorted(noms)},
        "codes_postaux": sorted(codes_postaux),
    }
    FICHIER.write_text(json.dumps(zone, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print({d: len(n) for d, n in zone["communes"].items()}, len(codes_postaux), "codes postaux")


if __name__ == "__main__":
    main()
