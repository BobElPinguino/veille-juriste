"""TotalEnergies : recherche « juriste » du site carrières."""

from dataclasses import replace

from src.modele import Offre
from src.sources.web import compacter, lire_page

NOM = "TotalEnergies"
URL_RECHERCHE = "https://jobs.totalenergies.com/fr_FR/careers/SearchJobs/juriste"


def collecter() -> list[Offre]:
    offres = {}
    for lien in lire_page(URL_RECHERCHE).select("a[href*='/careers/JobDetail/']"):
        intitule = compacter(lien.get_text(" "))
        numero = lien["href"].rstrip("/").split("/")[-1]
        if intitule and numero not in offres:
            offres[numero] = Offre(
                id=f"totalenergies:{numero}",
                source=NOM,
                intitule=intitule,
                organisme=NOM,
                ville="Non précisée",
                type_contrat="Non précisé",
                lien=lien["href"],
            )
    return list(offres.values())


def completer(offre: Offre) -> Offre:
    page = lire_page(offre.lien)
    champs = {
        compacter(nom.get_text()): compacter(nom.find_next_sibling("dd").get_text(" "))
        for nom in page.select("dt")
        if nom.find_next_sibling("dd")
    }
    if page.main is None or not champs:  # chaque champ est facultatif
        raise ValueError(f"fiche illisible : {offre.lien}")
    for code in page.main.select("script, style"):
        code.decompose()
    return replace(
        offre,
        organisme=champs.get("Société employeur") or offre.organisme,
        ville=champs.get("Ville") or offre.ville,
        type_contrat=champs.get("Type de contrat") or offre.type_contrat,
        description=page.main.get_text("\n"),
    )
