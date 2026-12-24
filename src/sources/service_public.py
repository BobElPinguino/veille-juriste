"""Choisir le service public (ex Place de l'emploi public) : flux RSS officiels."""

import re
from dataclasses import replace
from urllib.parse import urlsplit

from src.modele import Offre
from src.sources.emploi_territorial import avec_departement
from src.sources.web import compacter, lire_flux, lire_page, texte_html

NOM = "Choisir le service public"
URL_FLUX = "https://place-ep-recrute.talent-soft.com/handlers/offerRss.ashx?LCID=1036&"
# Chaque flux est limité à 20 offres et les ministères publient par lots :
# croiser le domaine et les métiers juridiques évite d'en manquer.
FLUX = (
    "Rss_JobFamily=3504",  # domaine « Affaires juridiques »
    "Rss_Profile=3832",  # Juriste marchés publics
    "Rss_Profile=3997",  # Juriste spécialisé
    "Rss_Profile=3998",  # Juriste spécialisé en juridiction
    "Rss_Profile=3835",  # Conseiller juridique
    "Rss_Profile=3856",  # Consultant juridique
    "Rss_Profile=3743",  # Chargé des affaires juridiques
    "Rss_Profile=4057",  # Rédacteur juridique
    "Rss_Profile=4125",  # Responsable des affaires juridiques
)

# Offres reprises d'Emploi-Territorial, avec la même référence sur les deux sites.
REFERENCE_TERRITORIALE = re.compile(r"O\d{15}")


def _identifiant(reference: str) -> str:
    """Même identifiant sur les deux sites, pour ne pas envoyer l'offre deux fois."""
    source = "emploi-territorial" if REFERENCE_TERRITORIALE.fullmatch(reference) else "service-public"
    return f"{source}:{reference}"


def collecter() -> list[Offre]:
    offres = {}
    for flux in FLUX:
        for item in lire_flux(URL_FLUX + flux):
            lien = urlsplit(item.findtext("link"))
            reference = lien.path.rstrip("/").split("/")[-1]
            offres[reference] = Offre(
                id=_identifiant(reference),
                source=NOM,
                intitule=compacter(item.findtext("title")).removeprefix(f"{reference} - "),
                organisme="Non précisé",
                ville="Non précisée",
                type_contrat="Non précisé",
                lien=f"https://{lien.netloc}{lien.path}",
                description=texte_html(item.findtext("description")),
            )
    return list(offres.values())


def completer(offre: Offre) -> Offre:
    """Le flux ne donne ni l'employeur ni le contrat : ils sont sur la fiche."""
    page = lire_page(offre.lien)

    def champ(selecteur: str, defaut: str) -> str:
        element = page.select_one(selecteur)
        return compacter(element.get_text(" ")) if element else defaut

    contrat = offre.type_contrat
    for titre in page.find_all("strong"):
        if compacter(titre.get_text()) == "Nature de l’emploi":
            contrat = compacter(titre.find_parent("li").get_text(" ")).removeprefix("Nature de l’emploi")
    return replace(
        offre,
        organisme=champ("li.ic--user", offre.organisme),
        ville=avec_departement(champ("li.ic--pin", offre.ville), offre.id.split(":")[1]),
        type_contrat=contrat.strip(),
    )
