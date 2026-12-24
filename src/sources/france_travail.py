"""API officielle France Travail « Offres d'emploi v2 »."""

import os
import re
from datetime import UTC, datetime, timedelta

import requests

from src.modele import Offre

NOM = "France Travail"
URL_JETON = "https://entreprise.francetravail.fr/connexion/oauth2/access_token"
URL_RECHERCHE = "https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search"
URL_OFFRE = "https://candidat.francetravail.fr/offres/recherche/detail/{id}"

# Fenêtre large : une panne de plusieurs jours ne fait perdre aucune offre,
# et la déduplication écarte celles déjà envoyées.
JOURS = 7
TAILLE_PAGE = 150
# L'API refuse un premier élément au-delà de 1000.
DEBUT_MAX = 1000
DELAI = 30


def _jeton() -> str:
    reponse = requests.post(
        URL_JETON,
        params={"realm": "/partenaire"},
        data={
            "grant_type": "client_credentials",
            "client_id": os.environ["FRANCE_TRAVAIL_CLIENT_ID"],
            "client_secret": os.environ["FRANCE_TRAVAIL_CLIENT_SECRET"],
            "scope": "api_offresdemploiv2 o2dsoffre",
        },
        timeout=DELAI,
    )
    reponse.raise_for_status()
    return reponse.json()["access_token"]


def _convertir(brut: dict) -> Offre:
    contrat = brut.get("typeContratLibelle") or brut.get("typeContrat") or "Non précisé"
    nature = brut.get("natureContrat") or ""
    if brut.get("alternance") or re.search("apprentissage|professionnalisation", nature, re.I):
        contrat += " (alternance)"
    return Offre(
        id=f"france-travail:{brut['id']}",
        source=NOM,
        intitule=brut["intitule"],
        organisme=(brut.get("entreprise") or {}).get("nom") or "Non précisé",
        ville=(brut.get("lieuTravail") or {}).get("libelle") or "Non précisée",
        type_contrat=contrat,
        lien=(brut.get("origineOffre") or {}).get("urlOrigine") or URL_OFFRE.format(id=brut["id"]),
        description=brut.get("description") or "",
    )


def collecter() -> list[Offre]:
    maintenant = datetime.now(UTC)
    format_date = "%Y-%m-%dT%H:%M:%SZ"
    parametres = {
        "motsCles": "juriste",
        "minCreationDate": (maintenant - timedelta(days=JOURS)).strftime(format_date),
        "maxCreationDate": maintenant.strftime(format_date),
    }
    entetes = {"Authorization": f"Bearer {_jeton()}", "Accept": "application/json"}

    offres = []
    for debut in range(0, DEBUT_MAX + 1, TAILLE_PAGE):
        reponse = requests.get(
            URL_RECHERCHE,
            params={**parametres, "range": f"{debut}-{debut + TAILLE_PAGE - 1}"},
            headers=entetes,
            timeout=DELAI,
        )
        reponse.raise_for_status()
        if reponse.status_code == 204:  # aucun résultat
            return offres
        page = reponse.json().get("resultats", [])
        offres.extend(_convertir(brut) for brut in page)
        if len(page) < TAILLE_PAGE:
            return offres
    print(f"[{NOM}] Plafond de pagination atteint : des offres peuvent manquer, réduire JOURS.")
    return offres
