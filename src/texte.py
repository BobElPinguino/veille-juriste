"""Normalisation de texte partagée par les filtres."""

import re
import unicodedata


def normaliser(texte: str) -> str:
    """Minuscules, sans accents, ponctuation remplacée par des espaces."""
    decompose = unicodedata.normalize("NFKD", texte.lower().replace("œ", "oe"))
    sans_accents = "".join(c for c in decompose if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", sans_accents).strip()
