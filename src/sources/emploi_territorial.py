"""Emploi-Territorial : flux RSS de la recherche « juriste »."""

import re
from dataclasses import replace

from bs4 import BeautifulSoup

from src.modele import Offre
from src.sources.web import compacter, lire_flux, lire_page

NOM = "Emploi-Territorial"
URL_FLUX = "https://www.emploi-territorial.fr/rss?adv-search=juriste"


def avec_departement(ville: str, reference: str) -> str:
    """Ajoute le département, donné par la référence : O069... pour le Rhône."""
    code = re.fullmatch(r"O(\d{3})\d{12}", reference)
    if not code or ville == "Non précisée" or re.search(r"\b\d{5}\b|\(\d{2,3}\)", ville):
        return ville
    return f"{ville} ({code[1].removeprefix('0')})"


def _champ(resume: BeautifulSoup, classe: str, defaut: str = "") -> str:
    bloc = resume.select_one(f"div.{classe}")
    if bloc is None:
        return defaut
    return compacter(bloc.get_text(" ")).partition(" : ")[2] or defaut


def collecter() -> list[Offre]:
    offres = []
    for item in lire_flux(URL_FLUX):
        resume = BeautifulSoup(item.findtext("description") or "", "html.parser")
        reference = item.findtext("guid").rsplit(":", 1)[-1]
        offres.append(
            Offre(
                id=f"emploi-territorial:{reference}",
                source=NOM,
                intitule=compacter(item.findtext("title")),
                organisme=_champ(resume, "employeur", "Non précisé"),
                ville=avec_departement(_champ(resume, "lieutravail", "Non précisée"), reference),
                type_contrat=_champ(resume, "typeemploi", "Non précisé"),
                lien=item.findtext("link").strip().split("?")[0],
                description=_champ(resume, "metier"),
            )
        )
    return offres


def completer(offre: Offre) -> Offre:
    """Ajoute descriptif, missions et profil, sans la présentation de l'employeur."""
    page = lire_page(offre.lien)
    blocs = page.select(
        ".offre-item-text .set-border-left-blue,"
        ".offre-item-text .set-border-left-yellow,"
        ".offre-item-text .set-border-left-orange"
    )
    if not blocs:
        raise ValueError(f"fiche illisible : {offre.lien}")
    return replace(offre, description="\n".join([offre.description, *(b.get_text("\n") for b in blocs)]))
