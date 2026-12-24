"""Mémoire des offres déjà traitées, dans un fichier JSON."""

import json
import os
from datetime import date
from pathlib import Path


class Memoire:
    """Un fichier illisible lève une erreur : repartir de zéro ferait taire des offres."""

    def __init__(self, chemin: Path):
        self.chemin = chemin
        contenu = json.loads(chemin.read_text("utf-8")) if chemin.exists() else {}
        self.sources: list[str] = contenu.get("sources_initialisees", [])
        self.offres: dict[str, str] = contenu.get("offres", {})

    def ajouter(self, id_offre: str) -> None:
        self.offres[id_offre] = date.today().isoformat()

    def enregistrer(self) -> None:
        self.chemin.parent.mkdir(parents=True, exist_ok=True)
        contenu = {"sources_initialisees": self.sources, "offres": self.offres}
        temporaire = self.chemin.with_suffix(".tmp")
        temporaire.write_text(json.dumps(contenu, ensure_ascii=False, indent=2) + "\n", "utf-8")
        os.replace(temporaire, self.chemin)
