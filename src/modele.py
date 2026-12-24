"""Modèle d'offre commun à toutes les sources."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Offre:
    id: str
    source: str
    intitule: str
    organisme: str
    ville: str
    type_contrat: str
    lien: str
    description: str = ""
